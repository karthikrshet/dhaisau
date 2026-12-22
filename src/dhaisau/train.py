"""Training files for NVIDIA NeMo, made only from people who agreed to training and are not in the test set."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .collect import Store
from .text import clean


@dataclass(frozen=True)
class Written:
    train: int
    check: int
    speakers: int


def manifests(store: Store, out: Path) -> Written:
    """``train.json`` and ``check.json``, one JSON object per line. No speaker is in both, or in the test set."""
    problems = store.problems()
    if problems:
        raise ValueError(f"fix the data first: {problems[0]}")
    clips = store.select(splits=["train"])
    people = sorted({c.speaker for c in clips}, key=lambda code: hashlib.sha256(f"check:{code}".encode()).hexdigest())
    if len(people) < 2:
        raise ValueError("training needs at least two people who agreed to it and were not picked for the test set")
    held = set(people[: max(1, len(people) // 7)])
    test = {c.speaker for c in store.select(checked=False)}
    if test & set(people):
        raise AssertionError("a test speaker reached the training set")
    out.mkdir(parents=True, exist_ok=True)
    counts = {"train": 0, "check": 0}
    files = {name: (out / f"{name}.json").open("w", encoding="utf-8") for name in counts}
    try:
        for clip in sorted(clips, key=lambda c: c.id):
            name = "check" if clip.speaker in held else "train"
            row = {"audio_filepath": str(store.path(clip).resolve()), "duration": clip.seconds, "text": clean(clip.text), "lang": clip.language}
            files[name].write(json.dumps(row, ensure_ascii=False) + "\n")
            counts[name] += 1
    finally:
        for file in files.values():
            file.close()
    return Written(counts["train"], counts["check"], len(people))
