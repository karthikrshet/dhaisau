"""Check a recording before anyone spends time or money on it. WAV only, standard library only."""

from __future__ import annotations

import io
import math
import sys
import wave
from array import array
from dataclasses import dataclass

RATE = 16_000
SHORTEST, LONGEST = 0.6, 20.0


@dataclass(frozen=True)
class Sound:
    seconds: float
    loudness: float
    """Average level in dB below full scale. Normal speech close to a phone is about -30 to -15."""
    clipped: float
    """Share of samples stuck at the limit, where the microphone was overloaded."""
    problems: tuple[str, ...]


def inspect(data: bytes) -> Sound:
    """Measure a 16 kHz mono 16-bit WAV file and list what is wrong with it."""
    try:
        with wave.open(io.BytesIO(data)) as file:
            shape = (file.getframerate(), file.getnchannels(), file.getsampwidth())
            if shape != (RATE, 1, 2):
                raise ValueError(f"needs 16000 Hz, mono, 16 bit, but is {shape[0]} Hz, {shape[1]} channel, {shape[2] * 8} bit")
            frames = file.getnframes()
            if frames > RATE * 120:
                raise ValueError("longer than two minutes")
            samples = array("h", file.readframes(frames))
    except (wave.Error, EOFError) as error:
        raise ValueError(f"not a readable WAV file ({error})") from None
    if sys.byteorder == "big":
        samples.byteswap()
    seconds = len(samples) / RATE
    power = sum(s * s for s in samples) / len(samples) if samples else 0.0
    loudness = 10 * math.log10(power / 32768**2) if power else -120.0
    clipped = sum(1 for s in samples if abs(s) >= 32767) / len(samples) if samples else 0.0
    problems = []
    if seconds < SHORTEST:
        problems.append("too short")
    if seconds > LONGEST:
        problems.append("too long")
    if loudness < -50:
        problems.append("too quiet")
    if clipped > 0.005:
        problems.append("distorted: too loud or too close")
    return Sound(round(seconds, 2), round(loudness, 1), round(clipped, 4), tuple(problems))
