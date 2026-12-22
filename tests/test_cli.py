import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from dhaisau import cli
from dhaisau.cli import main
from dhaisau.collect import Store

from .conftest import CODES, Pack

Say = Callable[..., tuple[int, str]]


@pytest.fixture
def say(capsys: pytest.CaptureFixture[str]) -> Say:
    def go(*words: object) -> tuple[int, str]:
        code = main([str(w) for w in words])
        return code, capsys.readouterr().out

    return go


def test_the_whole_way_from_a_zip_file_to_a_scoreboard(tmp_path: Path, pack: Pack, say: Say) -> None:
    data, runs = tmp_path / "data", tmp_path / "runs"
    code, text = say("data", "add", data, *(pack(c, language=("hi", "kn")[n % 2], seed=n + 1) for n, c in enumerate(CODES[:8])))
    assert (code, text.count("8 clips added")) == (0, 8)
    assert say("data", "add", data, pack(CODES[0])) == (1, f"{CODES[0]}.zip: refused. {CODES[0]} is already here\n")
    assert "Everything adds up" in say("data", "status", data)[1]
    assert "64 clips to hear" in say("data", "review", data)[1]
    decisions = tmp_path / "decisions.json"
    decisions.write_text(json.dumps({"who": "KS", "decisions": dict.fromkeys(Store(data).clips, True)}))
    assert say("data", "decide", data, decisions)[1] == "64 accepted, 0 deleted\n"

    # A model that knows every answer, and one that always adds a zero.
    truth = {c.id: c.rupees for c in Store(data).clips.values()}
    script = tmp_path / "model.py"
    script.write_text(f"import json, sys\nfrom pathlib import Path\ntruth = {truth}\nfor line in sys.stdin:\n"
                      "  n = truth[Path(json.loads(line)['file']).stem]\n  print(json.dumps({'text': f'₹{n}' + sys.argv[1]}), flush=True)\n", "utf-8")
    for name, tail in (("good", "."), ("tenfold", "0")):
        command = f'"{Path(sys.executable).as_posix()}" -X utf8 "{script.as_posix()}" {tail}'
        code, text = say("run", "program", data, runs / name, "--model", name, "--command", command)
        assert code == 0, text
        assert "0 failed" in text
    code, text = say("board", data, runs / "good", runs / "tenfold", "--publish", tmp_path / "site")
    assert code == 1
    assert "not confirmed by a person" in text
    code, text = say("board", data, runs / "good", "--publish", tmp_path / "site")
    assert code == 0, text
    board = json.loads((tmp_path / "site" / "board.json").read_text("utf-8"))
    assert board["models"][0]["right"] == board["clips"] > 0
    assert board["mistakes"] == []
    assert say("compare", data, runs / "tenfold", runs / "good")[1].startswith(("better: +100.0%", "too few"))

    code, text = say("data", "withdraw", data, CODES[0])
    assert text.startswith("8 clips deleted")
    assert not list(data.glob(f"audio/{CODES[0]}*"))


def test_the_guard_by_typing(monkeypatch: pytest.MonkeyPatch, say: Say) -> None:
    lines = iter(["dhai sau", "haan"])
    monkeypatch.setattr("builtins.input", lambda _: next(lines))
    assert "₹250 भेज दिए" in say("guard")[1]

    def closed(_: str) -> str:
        raise EOFError

    monkeypatch.setattr("builtins.input", closed)
    assert say("guard")[0] == 0


@pytest.mark.parametrize(("words", "why"), [
    (["run", "whisper", "DATA", "out"], "--model must be"), (["run", "program", "DATA", "out"], "needs --command"),
    (["run", "sarvam", "DATA", "out"], "SARVAM_API_KEY"), (["board", "DATA", "out"], "No such file"), (["data", "decide", "DATA", "none.json"], "No such file"),
    (["data", "withdraw", "DATA", "x"], "8 letters"), (["guard", "--sandpay", "https://api.razorpay.com"], "this machine"),
])
def test_mistakes_are_explained_without_a_traceback(words: list[str], why: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["dhaisau", *words])
    with pytest.raises(SystemExit) as caught:
        cli.run()
    assert caught.value.code == 2
    assert why in capsys.readouterr().err


def test_a_paid_service_will_not_start_without_a_limit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SARVAM_API_KEY", "k")
    with pytest.raises(ValueError, match="spending limit"):
        main(["run", "sarvam", str(tmp_path), str(tmp_path / "out")])
