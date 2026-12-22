"""Small synthetic packs, so that no test needs a microphone, a network or a real voice."""

from __future__ import annotations

import io
import json
import math
import wave
import zipfile
from array import array
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from dhaisau.collect import CONSENT, Store
from dhaisau.prompts import sheet

CODES = ["MTCBGXPL", "PHTBU8WU", "RGKZN7RF", "W94KNXAQ", "BHTEPTUT", "EXA4FKET", "LEWCTMBS", "LMR3CCJY", "QWERTY22", "ZXCVBN33", "ASDFGH44", "PLMNKB55"]


def tone(seconds: float = 1.0, level: float = 0.2, rate: int = 16_000, channels: int = 1) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setparams((channels, 2, rate, 0, "NONE", ""))
        file.writeframes(array("h", [int(32767 * level * math.sin(n / 8)) for n in range(int(seconds * rate) * channels)]).tobytes())
    return out.getvalue()


Pack = Callable[..., Path]


@pytest.fixture
def pack(tmp_path: Path) -> Pack:
    def make(code: str = CODES[0], *, language: str = "hi", seed: int = 1, change: dict[str, Any] | None = None, audio: dict[int, bytes] | None = None,
             **consent: Any) -> Path:
        prompts = sheet(language, 8, seed)  # type: ignore[arg-type]
        session: dict[str, Any] = {
            "format": 1, "sheet": {"language": language, "seed": seed, "size": 8},
            "speaker": {"code": code, "language": language, "region": "Karnataka", "age": "18-25", "place": "home"},
            "consent": {"form": CONSENT, "shown": "en", "adult": True, "record": True, "publish": True, "services": True, "train": True,
                        "date": "2026-12-23", **consent},
            "clips": [{"prompt": p.id, "file": f"{n:03}.wav"} for n, p in enumerate(prompts)],
        }
        for key, value in (change or {}).items():
            session[key] = {**session[key], **value} if isinstance(value, dict) else value
        path = tmp_path / f"{code}.zip"
        with zipfile.ZipFile(path, "w") as file:
            file.writestr("session.json", json.dumps(session))
            for n in range(len(prompts)):
                file.writestr(f"{n:03}.wav", (audio or {}).get(n, tone(1 + n / 100)))
        return path

    return make


@pytest.fixture
def store(tmp_path: Path, pack: Pack) -> Store:
    """Twelve people, all checked."""
    full = Store(tmp_path / "data")
    for n, code in enumerate(CODES):
        full.add(pack(code, language=("hi", "kn")[n % 2], seed=n + 1))
    full.decide("KS", dict.fromkeys(full.clips, True))
    return full
