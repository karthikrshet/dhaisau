import json
import zipfile
from pathlib import Path
from typing import Any

import pytest

from dhaisau.audio import inspect
from dhaisau.collect import Store
from dhaisau.prompts import sheet
from dhaisau.review import read_decisions, review_page

from .conftest import CODES, Pack, tone


def test_adding_a_pack_takes_the_amounts_from_the_sheet_not_from_the_file(tmp_path: Path, pack: Pack) -> None:
    store = Store(tmp_path / "d")
    speaker, kept, refused = store.add(pack())
    assert (speaker.code, len(kept), refused) == (CODES[0], 8, [])
    assert [c.rupees for c in kept] == [p.rupees for p in sheet("hi", 8, 1)]
    assert Store(tmp_path / "d").clips == store.clips
    assert store.problems() == []


@pytest.mark.parametrize(("change", "consent", "why"), [
    ({}, {"adult": False}, "did not agree"), ({}, {"record": "yes"}, "did not agree"), ({}, {"form": "2020-01"}, "current form"),
    ({}, {"date": "someday"}, "not complete"), ({"speaker": {"code": "../../etc"}}, {}, "bad volunteer code"),
    ({"speaker": {"region": "Call me on 98450"}}, {}, "region"), ({"speaker": {"age": "17"}}, {}, "age"),
    ({"sheet": {"seed": -1}}, {}, "sheet number"), ({"clips": 7}, {}, "not made by"), ({"sheet": {"size": 10**9}}, {}, "sheet number"),
])
def test_bad_packs_are_refused_and_leave_nothing_behind(tmp_path: Path, pack: Pack, change: dict[str, Any], consent: dict[str, Any], why: str) -> None:
    store = Store(tmp_path / "d")
    with pytest.raises(ValueError, match=why):
        store.add(pack(change=change, **consent))
    assert not (tmp_path / "d").exists()


def test_a_file_name_cannot_escape_the_folder(tmp_path: Path, pack: Pack) -> None:
    path = pack()
    with zipfile.ZipFile(path, "a") as file:
        file.writestr("../../evil.wav", tone())
    first = sheet("hi", 8, 1)[0].id
    changed = tmp_path / "evil.zip"
    with zipfile.ZipFile(path) as old, zipfile.ZipFile(changed, "w") as new:
        session = json.loads(old.read("session.json"))
        session["clips"] = [{"prompt": first, "file": "../../evil.wav"}]
        new.writestr("session.json", json.dumps(session))
        new.writestr("../../evil.wav", tone())
    store = Store(tmp_path / "d")
    store.add(changed)
    assert [p.name for p in (tmp_path / "d" / "audio").iterdir()] == [f"{CODES[0]}-{first}.wav"]
    assert not list(tmp_path.parent.glob("evil.wav"))


def test_bad_recordings_are_left_out_with_a_reason(tmp_path: Path, pack: Pack) -> None:
    bad = {0: tone(0.2), 1: tone(level=0.0001), 2: tone(level=5 / 5), 3: b"RIFF", 4: tone(rate=8000), 5: tone(channels=2)}
    bad[2] = tone(level=1.0).replace(b"\x00\x00", b"\xff\x7f")
    _, kept, refused = Store(tmp_path / "d").add(pack(audio=bad))
    text = "\n".join(refused)
    assert len(kept) == 8 - len(refused)
    for why in ("too short", "too quiet", "not a readable WAV", "8000 Hz", "2 channel"):
        assert why in text


def test_inspect_measures() -> None:
    sound = inspect(tone(2.0, 0.5))
    assert (sound.seconds, sound.problems) == (2.0, ())
    assert -10 < sound.loudness < -8


def test_withdrawing_removes_everything_for_good(store: Store, pack: Pack) -> None:
    assert store.withdraw(CODES[0]) == 8
    again = Store(store.folder)
    assert CODES[0] not in again.speakers
    assert not list((store.folder / "audio").glob(f"{CODES[0]}*"))
    with pytest.raises(ValueError, match="withdrawn"):
        again.add(pack(CODES[0]))
    assert again.problems() == []


def test_splits_do_not_depend_on_who_else_is_there(tmp_path: Path, pack: Pack, store: Store) -> None:
    alone = Store(tmp_path / "alone")
    speaker, _, _ = alone.add(pack(CODES[3], language="kn", seed=4))
    assert speaker.split == store.speakers[CODES[3]].split


def test_what_people_did_not_agree_to_does_not_happen(tmp_path: Path, pack: Pack) -> None:
    store = Store(tmp_path / "d")
    for code in CODES:
        store.add(pack(code, publish=False, train=False))
    assert {s.split for s in store.speakers.values()} == {"private"}
    store = Store(tmp_path / "e")
    for code in CODES:
        store.add(pack(code, train=False))
    assert "train" not in {s.split for s in store.speakers.values()}


def test_listening(tmp_path: Path, pack: Pack) -> None:
    store = Store(tmp_path / "d")
    store.add(pack())
    page, waiting = review_page(store)
    assert waiting == 8
    assert page.read_text("utf-8").count("<audio") == 8
    ids = list(store.clips)
    saved = tmp_path / "decisions.json"
    saved.write_text(json.dumps({"who": "KS", "decisions": {ids[0]: True, ids[1]: False}}))
    assert store.decide(*read_decisions(saved)) == (1, 1)
    assert [c.id for c in store.select(splits=["public", "private", "train"])] == [ids[0]]
    assert not (store.folder / "audio" / f"{ids[1]}.wav").exists()
    with pytest.raises(ValueError, match="no such clip"):
        store.decide("KS", {"nope": True})
    with pytest.raises(ValueError, match="initials"):
        store.decide("", {})
    saved.write_text("[]")
    with pytest.raises(ValueError, match="listening page"):
        read_decisions(saved)


def test_changed_missing_and_extra_files_are_noticed(store: Store) -> None:
    a, b, *_ = store.clips.values()
    store.path(a).write_bytes(tone(3))
    store.path(b).unlink()
    (store.folder / "audio" / "stray.wav").write_bytes(b"")
    text = "\n".join(store.problems())
    assert "has changed" in text
    assert "is missing" in text
    assert "stray.wav" in text


def test_the_same_person_cannot_be_added_twice(store: Store, pack: Pack) -> None:
    with pytest.raises(ValueError, match="already here"):
        store.add(pack(CODES[1]))
