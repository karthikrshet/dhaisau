import csv
import json
from collections.abc import Callable
from pathlib import Path

import pytest

from dhaisau.board import board, compare, interval, mark, publish
from dhaisau.cli import main
from dhaisau.collect import Clip, Store
from dhaisau.score import Outcome
from dhaisau.train import manifests

from .conftest import CODES, Pack


def answer(store: Store, folder: Path, say: Callable[[Clip], str], *, hosted: bool = False, provider: str = "fake") -> Path:
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({"provider": provider, "model": folder.name, "hosted": hosted, "settings": {}}))
    rows = [{"clip": c.id, "sha256": c.sha256, "at": "", "cost": "0", "raw": {"text": say(c)}} for c in store.select(checked=False)]
    (folder / "answers.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return folder


def right(clip: Clip) -> str:
    return f"₹{clip.rupees}"


def test_a_perfect_run_still_has_a_margin(store: Store, tmp_path: Path) -> None:
    good = answer(store, tmp_path / "good", right)
    result, blocks = board(store, [good])
    model = result["models"][0]
    assert model["right"] == model["clips"] == len(store.select())
    low, high = model["right_range"]
    assert 0.9 < low < 1
    assert high == 1
    assert blocks == []
    assert result["preview"] is True
    assert {(p["language"], p["group"]) for p in model["parts"]} == {(a, b) for a in ("hi", "kn") for b in ("plain", "fraction", "close", "mixed")}


def test_no_margin_from_a_handful_of_people(tmp_path: Path, pack: Pack) -> None:
    store = Store(tmp_path / "d")
    store.add(pack(train=False))
    marked, _ = mark(store, answer(store, tmp_path / "r", right), checked=False)
    assert interval(marked, Outcome.RIGHT) is None


def test_wrong_amounts_wait_for_a_person(store: Store, tmp_path: Path) -> None:
    run = answer(store, tmp_path / "ten", lambda c: f"₹{c.rupees * 10}")
    result, blocks = board(store, [run])
    total = len(store.select())
    assert result["models"][0]["ten_times"] == total
    assert f"{total} wrong amounts not confirmed" in blocks[0]
    path = run / "mistakes.csv"
    rows = list(csv.reader(path.open(encoding="utf-8-sig", newline="")))
    for row in rows[1:]:
        row[4] = "Yes"
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        csv.writer(file).writerows(rows)
    result, blocks = board(store, [run])
    assert blocks == []
    site = tmp_path / "site"
    publish(store, result, site)
    shown = {p.stem for p in (site / "audio").iterdir()}
    assert shown == {c.id for c in store.select(splits=["public"])}  # nothing from the private part
    store.withdraw(next(iter(shown)).split("-")[0])
    publish(store, board(store, [run])[0], site)
    assert len(list((site / "audio").iterdir())) < len(shown)


def test_a_transcript_cannot_become_a_formula(store: Store, tmp_path: Path) -> None:
    run = answer(store, tmp_path / "r", lambda c: f"=1 ₹{c.rupees * 3}")
    board(store, [run])
    rows = list(csv.DictReader((run / "mistakes.csv").open(encoding="utf-8-sig", newline="")))
    assert rows
    assert all(r["transcript"].startswith("'=") for r in rows)


def test_hosted_results_need_permission_and_everyone_gets_the_same_clips(tmp_path: Path, pack: Pack) -> None:
    store = Store(tmp_path / "d")
    for n, code in enumerate(CODES):
        store.add(pack(code, services=n > 1, train=False))
    store.decide("KS", dict.fromkeys(store.clips, True))
    ours = answer(store, tmp_path / "ours", right)
    theirs = answer(store, tmp_path / "theirs", right, hosted=True, provider="sarvam")
    result, blocks = board(store, [ours, theirs])
    assert blocks == ["theirs: no written permission from sarvam on record"]
    assert [m["clips"] for m in result["models"]] == [80, 80]
    assert board(store, [ours, theirs], permissions={"sarvam": "email of 5 January 2027"})[1] == []


def test_comparing(store: Store, tmp_path: Path) -> None:
    good, bad = answer(store, tmp_path / "good", right), answer(store, tmp_path / "bad", lambda c: "hello")
    half = answer(store, tmp_path / "half", lambda c: right(c) if c.rupees % 2 else "")
    assert compare(store, bad, good)["verdict"] == "better"
    assert compare(store, good, bad)["verdict"] == "worse"
    assert compare(store, half, half)["verdict"] == "no clear difference"
    result, _ = board(store, [good, bad])
    assert {m["name"]: m["ahead_of"] for m in result["models"]} == {"good": ["bad"], "bad": []}


def test_unfinished_runs_are_not_published(store: Store, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run = answer(store, tmp_path / "r", right)
    path = run / "answers.jsonl"
    path.write_text("".join(path.read_text().splitlines(keepends=True)[:-1]))
    assert main(["board", str(store.folder), str(run), "--publish", str(tmp_path / "site")]) == 1
    assert "1 clips have no answer" in capsys.readouterr().out
    assert not (tmp_path / "site").exists()


def test_training_never_touches_the_test(store: Store, pack: Pack, tmp_path: Path) -> None:
    for n, code in enumerate(["DHAKAR22", "DHAKAR33", "DHAKAR44", "DHAKAR55", "DHAKAR66", "DHAKAR77", "DHAKAR88", "DHAKAR99", "DHAKARAA", "DHAKARBB", "DHAKARCC", "DHAKARDD"]):
        store.add(pack(code, language=("hi", "kn")[n % 2], seed=n + 20))
    store.decide("KS", dict.fromkeys(store.clips, True))
    made = manifests(store, tmp_path / "out")
    rows = {name: [json.loads(line) for line in (tmp_path / "out" / f"{name}.json").read_text("utf-8").splitlines()] for name in ("train", "check")}
    people = {name: {Path(r["audio_filepath"]).name[:8] for r in some} for name, some in rows.items()}
    test = {c.speaker for c in store.select()}
    assert (len(rows["train"]), len(rows["check"])) == (made.train, made.check)
    assert people["train"]
    assert people["check"]
    assert not people["train"] & people["check"]
    assert not (people["train"] | people["check"]) & test
    assert {r["lang"] for r in rows["train"]} == {r["lang"] for r in rows["check"]}


def test_training_needs_people_who_agreed(tmp_path: Path, pack: Pack) -> None:
    store = Store(tmp_path / "d")
    store.add(pack(train=False))
    with pytest.raises(ValueError, match="at least two people"):
        manifests(store, tmp_path / "out")
