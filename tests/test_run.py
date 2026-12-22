import io
import json
import sys
import urllib.error
import urllib.request
from decimal import Decimal
from email.message import Message
from pathlib import Path
from typing import IO, Any

import pytest

from dhaisau.collect import Store
from dhaisau.providers import ElevenLabs, Hosted, Program, Raw, Sarvam, ServiceError, _NoRedirect, text_of
from dhaisau.run import answers, run

from .conftest import CODES, Pack, tone


class Fake:
    """Hears every amount correctly, unless told to fail."""

    name, model, hosted = "fake", "one", False
    settings: dict[str, str] = {}  # noqa: RUF012

    def __init__(self, fail: dict[int, ServiceError] | None = None) -> None:
        self.asked: list[str] = []
        self.fail = fail or {}

    def hear(self, path: Path, language: str) -> Raw:
        self.asked.append(path.stem)
        if len(self.asked) in self.fail:
            raise self.fail[len(self.asked)]
        return {"text": path.stem}

    def close(self) -> None:
        pass


class Paid(Fake):
    hosted = True


def test_a_run_can_stop_and_go_on(store: Store, tmp_path: Path) -> None:
    out = tmp_path / "run"
    total = len(store.select())
    first = run(store, Fake({5: ServiceError("no", fatal=True)}), out)
    assert (first.done, first.stopped) == (4, "no")
    second = Fake()
    report = run(store, second, out)
    assert (report.already, report.done, report.stopped) == (4, total - 4, None)
    assert len(second.asked) == total - 4
    assert run(store, Fake(), out).done == 0


def test_a_half_written_answer_is_asked_again(store: Store, tmp_path: Path) -> None:
    out = tmp_path / "run"
    run(store, Fake(), out)
    path = out / "answers.jsonl"
    path.write_text(path.read_text("utf-8")[:-30], "utf-8")
    assert run(store, Fake(), out).done == 1
    assert len(answers(out)) == len(store.select())


def test_three_failures_in_a_row_stop_the_run_but_one_does_not(store: Store, tmp_path: Path) -> None:
    bad = ServiceError("bad clip")
    report = run(store, Fake({2: bad}), tmp_path / "a")
    assert (len(report.failed), report.stopped) == (1, None)
    assert "three clips" in (run(store, Fake({2: bad, 3: bad, 4: bad}), tmp_path / "b").stopped or "")


def test_the_spending_limit_is_never_passed_even_over_several_runs(store: Store, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="spending limit"):
        run(store, Paid(), tmp_path / "x")
    price, limit = Decimal(3600), Decimal(10)  # one rupee a second
    for _ in range(3):
        report = run(store, Paid(), tmp_path / "x", price=price, limit=limit)
        assert report.spent <= limit
        assert "limit" in (report.stopped or "")
    assert report.spent > limit - 2
    failing = run(store, Paid({1: ServiceError("x")}), tmp_path / "y", price=price, limit=limit)
    assert failing.done < 10  # a failed clip counts as spent


def test_voices_go_to_a_company_only_with_consent(tmp_path: Path, pack: Pack) -> None:
    store = Store(tmp_path / "d")
    for n, code in enumerate(CODES[:4]):
        store.add(pack(code, services=n != 0, train=False))
    provider = Paid()
    report = run(store, provider, tmp_path / "r", checked=False, price=Decimal(1), limit=Decimal(100))
    assert report.withheld == 8
    assert not [a for a in provider.asked if a.startswith(CODES[0])]
    assert len(set(Fake().asked)) == 0


def test_answers_from_two_models_never_mix(store: Store, tmp_path: Path) -> None:
    run(store, Fake(), tmp_path / "r")
    other = Fake()
    other.model = "two"
    with pytest.raises(ValueError, match="another model"):
        run(store, other, tmp_path / "r")


def _service(kind: type[Hosted], monkeypatch: pytest.MonkeyPatch, replies: list[Any]) -> tuple[Any, list[urllib.request.Request], list[float]]:
    seen: list[urllib.request.Request] = []
    slept: list[float] = []

    def opener(request: urllib.request.Request, timeout: float) -> IO[bytes]:
        seen.append(request)
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode() if not isinstance(reply, bytes) else reply)

    monkeypatch.setenv(kind.variable, "secret-key")
    return kind(opener=opener, sleep=slept.append), seen, slept  # type: ignore[call-arg]


def _http(code: int, body: str = "", wait: str | None = None) -> urllib.error.HTTPError:
    headers = Message()
    if wait:
        headers["Retry-After"] = wait
    return urllib.error.HTTPError("https://x", code, "", headers, io.BytesIO(body.encode()))


@pytest.fixture
def clip(tmp_path: Path) -> Path:
    path = tmp_path / "c.wav"
    path.write_bytes(tone())
    return path


def test_sarvam_gets_what_its_documentation_asks_for(monkeypatch: pytest.MonkeyPatch, clip: Path) -> None:
    service, seen, _ = _service(Sarvam, monkeypatch, [{"request_id": "1", "transcript": "ढाई सौ", "language_code": "hi-IN"}])
    assert text_of(service.hear(clip, "hi")) == "ढाई सौ"
    body = seen[0].data
    assert isinstance(body, bytes)
    assert seen[0].full_url == "https://api.sarvam.ai/speech-to-text"
    assert seen[0].get_header("Api-subscription-key") == "secret-key"
    for part in (b'name="model"\r\n\r\nsaaras:v4\r\n', b'name="language_code"\r\n\r\nhi-IN\r\n', b'name="mode"\r\n\r\ntranscribe\r\n', b'filename="clip.wav"', clip.read_bytes()):
        assert part in body


def test_elevenlabs_gets_what_its_documentation_asks_for(monkeypatch: pytest.MonkeyPatch, clip: Path) -> None:
    service, seen, _ = _service(ElevenLabs, monkeypatch, [{"text": "₹250", "language_code": "kan", "words": []}])
    assert text_of(service.hear(clip, "kn")) == "₹250"
    body = seen[0].data
    assert isinstance(body, bytes)
    assert seen[0].full_url == "https://api.elevenlabs.io/v1/speech-to-text"
    assert seen[0].get_header("Xi-api-key") == "secret-key"
    for part in (b'name="model_id"\r\n\r\nscribe_v2\r\n', b'name="language_code"\r\n\r\nkn\r\n', b'name="tag_audio_events"\r\n\r\nfalse\r\n'):
        assert part in body


def test_busy_services_are_asked_again_and_told_how_long(monkeypatch: pytest.MonkeyPatch, clip: Path) -> None:
    service, _, slept = _service(Sarvam, monkeypatch, [_http(429, wait="7"), _http(503), {"transcript": ""}])
    assert service.hear(clip, "hi") == {"transcript": ""}
    assert slept == [7.0, 4.0]
    service, _, slept = _service(Sarvam, monkeypatch, [urllib.error.URLError("down")] * 4)
    with pytest.raises(ServiceError, match="could not reach"):
        service.hear(clip, "hi")
    assert len(slept) == 3


@pytest.mark.parametrize(("reply", "fatal"), [(_http(401, "bad secret-key"), True), (_http(402), True), (_http(422), False), (b"<html>", False), ([], False), ({"a": 1}, False)])
def test_other_failures_are_not_repeated_and_never_show_the_key(monkeypatch: pytest.MonkeyPatch, clip: Path, reply: Any, fatal: bool) -> None:
    service, seen, _ = _service(Sarvam, monkeypatch, [reply])
    with pytest.raises(ServiceError) as caught:
        service.hear(clip, "hi")
    assert caught.value.fatal is fatal
    assert "secret-key" not in str(caught.value)
    assert len(seen) == 1


def test_a_key_is_needed_and_redirects_are_not_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    with pytest.raises(ValueError, match="SARVAM_API_KEY"):
        Sarvam()
    assert _NoRedirect().redirect_request() is None  # type: ignore[func-returns-value]


def test_any_program_can_be_a_model(tmp_path: Path, clip: Path) -> None:
    script = tmp_path / "model.py"
    script.write_text("import json, sys\nfor line in sys.stdin:\n  a = json.loads(line)\n  print(json.dumps({'text': a['language']}), flush=True)\n")
    program = Program(f'"{Path(sys.executable).as_posix()}" "{script.as_posix()}"', "mine")
    try:
        assert [program.hear(clip, language)["text"] for language in ("hi", "kn")] == ["hi", "kn"]
    finally:
        program.close()
    script.write_text("print('loading...', flush=True)")
    program = Program(f'"{Path(sys.executable).as_posix()}" "{script.as_posix()}"', "mine")
    try:
        with pytest.raises(ServiceError) as caught:
            program.hear(clip, "hi")
        assert caught.value.fatal
    finally:
        program.close()
