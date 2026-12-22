"""The test set: volunteers' recordings, what they agreed to, and who has checked them.

A data folder looks like this, and stays out of git::

    speakers.jsonl   one line per volunteer: a random code, never a name
    clips.jsonl      one line per recording, with the true amount
    audio/           the recordings
    withdrawn.txt    codes of people who left, so that they cannot come back by accident
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import zipfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Literal

from .audio import inspect
from .prompts import Prompt, sheet

CONSENT = "2026-12"
"""Version of the consent form. A pack that agreed to any other text is refused."""
Split = Literal["public", "private", "train"]
_CODE = re.compile(r"[A-Z2-9]{8}")
_MOST_BYTES = 200_000_000
_MOST_CLIP = 4_000_000
_CHOICES: dict[str, set[str]] = {
    "language": {"hi", "kn"},
    "age": {"18-25", "26-40", "41-60", "61+"},
    "place": {"quiet", "home", "street"},
}


@dataclass(frozen=True)
class Speaker:
    code: str
    language: str
    region: str
    age: str
    place: str
    publish: bool
    """Agreed that the recordings may be downloaded by anyone."""
    services: bool
    """Agreed that the recordings may be sent to speech companies."""
    train: bool
    """Agreed that the recordings may be used to improve a model."""
    agreed_on: str
    read_in: str
    """The language of the consent form they read."""
    form: str = CONSENT
    synthetic: bool = False
    """Made by a computer voice, to test the software. Never mixed with people."""

    @property
    def split(self) -> Split:
        """Decided by the code alone, so adding people never moves anyone else."""
        if not self.publish:
            return "private"
        slot = hashlib.sha256(self.code.encode()).digest()[0] % 10
        if slot < 2:
            return "private"
        return "train" if slot < 4 and self.train else "public"


@dataclass(frozen=True)
class Clip:
    id: str
    speaker: str
    language: str
    group: str
    rupees: int
    text: str
    sha256: str
    seconds: float
    checked_by: str | None = None
    """Initials of the person who listened and agreed that this amount is what was said."""


def _lines(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def _save(path: Path, rows: Iterable[object]) -> None:
    """Write next to the file and swap, so a crash never leaves half a file."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text("".join(json.dumps(asdict(r), ensure_ascii=False) + "\n" for r in rows), "utf-8")  # type: ignore[call-overload]
    os.replace(temporary, path)


class Store:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.speakers = {row["code"]: Speaker(**row) for row in _lines(folder / "speakers.jsonl")}
        self.clips = {row["id"]: Clip(**row) for row in _lines(folder / "clips.jsonl")}
        gone = folder / "withdrawn.txt"
        self.withdrawn = set(gone.read_text("utf-8").split()) if gone.exists() else set()

    def path(self, clip: Clip) -> Path:
        return self.folder / "audio" / f"{clip.id}.wav"

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        _save(self.folder / "speakers.jsonl", self.speakers.values())
        _save(self.folder / "clips.jsonl", self.clips.values())

    def select(self, *, splits: Iterable[Split] = ("public", "private"), checked: bool = True) -> list[Clip]:
        wanted = set(splits)
        return [c for c in self.clips.values() if self.speakers[c.speaker].split in wanted and (c.checked_by or not checked)]

    def add(self, pack: Path) -> tuple[Speaker, list[Clip], list[str]]:
        """Read one volunteer's zip. Returns the speaker, the clips kept, and why others were not."""
        with zipfile.ZipFile(pack) as archive:
            sizes = {info.filename: info.file_size for info in archive.infolist()}
            if len(sizes) > 500 or sum(sizes.values()) > _MOST_BYTES or sizes.get("session.json", 0) > 1_000_000:
                raise ValueError(f"{pack.name} is too large")
            try:
                session = json.loads(archive.read("session.json"))
                speaker, prompts, recorded = _session(session)
            except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
                raise ValueError(f"{pack.name} was not made by the recording page") from None
            if speaker.code in self.withdrawn:
                raise ValueError(f"{speaker.code} has withdrawn, so this pack is refused")
            if speaker.code in self.speakers:
                raise ValueError(f"{speaker.code} is already here")
            kept: list[Clip] = []
            refused: list[str] = []
            audio: dict[str, bytes] = {}
            for prompt_id, name in recorded.items():
                prompt = prompts.get(prompt_id)
                if prompt is None or name not in sizes:
                    refused.append(f"{prompt_id}: not on this sheet, or the recording is missing")
                    continue
                if sizes[name] > _MOST_CLIP:
                    refused.append(f"{prompt_id}: file too large")
                    continue
                data = archive.read(name)
                try:
                    sound = inspect(data)
                except ValueError as error:
                    refused.append(f"{prompt_id}: {error}")
                    continue
                if sound.problems:
                    refused.append(f"{prompt_id}: {', '.join(sound.problems)}")
                    continue
                clip = Clip(f"{speaker.code}-{prompt.id}", speaker.code, prompt.language, prompt.group, prompt.rupees, prompt.text,
                            hashlib.sha256(data).hexdigest(), sound.seconds)
                kept.append(clip)
                audio[clip.id] = data  # our own name, never one from the zip
        if not kept:
            raise ValueError(f"nothing usable in {pack.name}: {'; '.join(refused) or 'no recordings'}")
        (self.folder / "audio").mkdir(parents=True, exist_ok=True)
        for clip in kept:
            self.path(clip).write_bytes(audio[clip.id])
            self.clips[clip.id] = clip
        self.speakers[speaker.code] = speaker
        self.save()
        return speaker, kept, refused

    def decide(self, who: str, decisions: dict[str, bool]) -> tuple[int, int]:
        """Record what a listener decided. Clips they rejected are deleted."""
        if not re.fullmatch(r"[\w.-]{2,20}", who):
            raise ValueError("the listener needs initials or a short name of 2 to 20 letters")
        strangers = set(decisions) - set(self.clips)
        if strangers:
            raise ValueError(f"no such clip: {sorted(strangers)[0]}")
        for clip_id, good in decisions.items():
            clip = self.clips[clip_id]
            if good:
                self.clips[clip_id] = replace(clip, checked_by=who)
            else:
                self.path(clip).unlink(missing_ok=True)
                del self.clips[clip_id]
        self.save()
        good_ones = sum(decisions.values())
        return good_ones, len(decisions) - good_ones

    def withdraw(self, code: str) -> int:
        """Delete everything from one person, and refuse them from now on."""
        if not _CODE.fullmatch(code):
            raise ValueError("a volunteer code has 8 letters and digits")
        mine = [c for c in self.clips.values() if c.speaker == code]
        for clip in mine:
            self.path(clip).unlink(missing_ok=True)
            del self.clips[clip.id]
        self.speakers.pop(code, None)
        self.withdrawn.add(code)
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "withdrawn.txt").write_text("".join(f"{c}\n" for c in sorted(self.withdrawn)), "utf-8")
        self.save()
        return len(mine)

    def problems(self) -> list[str]:
        """Everything that does not add up. An empty list is what you want."""
        out = []
        for clip in self.clips.values():
            path = self.path(clip)
            if clip.speaker not in self.speakers:
                out.append(f"{clip.id}: no consent record for {clip.speaker}")
            if not path.exists():
                out.append(f"{clip.id}: recording is missing")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != clip.sha256:
                out.append(f"{clip.id}: recording has changed since it was added")
        known = {self.path(c).name for c in self.clips.values()}
        folder = self.folder / "audio"
        for path in sorted(folder.glob("*")) if folder.exists() else []:
            if path.name not in known:
                out.append(f"{path.name}: a recording that belongs to no clip")
        if len({s.synthetic for s in self.speakers.values()}) > 1:
            out.append("computer voices and people are in the same folder")
        return out


def _session(raw: dict[str, Any]) -> tuple[Speaker, dict[str, Prompt], dict[str, str]]:
    """Trust nothing in the file: check every field, and rebuild the true amounts from the seed."""
    who, agreed, paper = raw["speaker"], raw["consent"], raw["sheet"]
    for field, allowed in _CHOICES.items():
        if who[field] not in allowed:
            raise ValueError(f"{field} is not one of {', '.join(sorted(allowed))}")
    if not isinstance(who["code"], str) or not _CODE.fullmatch(who["code"]):
        raise ValueError("bad volunteer code")
    region = who["region"]
    if not isinstance(region, str) or not re.fullmatch(r"[^\W\d_](?:[^\W\d_]|[ .\u0900-\u0dff-]){1,39}", region):
        raise ValueError("region must be the name of a state or district")
    if agreed["form"] != CONSENT:
        raise ValueError(f"the volunteer agreed to form {agreed['form']!r}, but the current form is {CONSENT}")
    if agreed["adult"] is not True or agreed["record"] is not True:
        raise ValueError("the volunteer did not agree to take part")
    if agreed["shown"] not in {"en", "hi", "kn"} or not re.fullmatch(r"20\d\d-\d\d-\d\d", str(agreed["date"])):
        raise ValueError("the consent record is not complete")
    if not (isinstance(paper["seed"], int) and 1 <= paper["seed"] <= 9999 and isinstance(paper["size"], int) and 4 <= paper["size"] <= 200):
        raise ValueError("bad sheet number")
    speaker = Speaker(who["code"], who["language"], region, who["age"], who["place"], agreed["publish"] is True,
                      agreed["services"] is True, agreed["train"] is True, agreed["date"], agreed["shown"], synthetic=raw.get("synthetic") is True)
    prompts = {p.id: p for p in sheet(paper["language"], paper["size"], paper["seed"])}
    recorded = {str(c["prompt"]): str(c["file"]) for c in raw["clips"]}
    return speaker, prompts, recorded
