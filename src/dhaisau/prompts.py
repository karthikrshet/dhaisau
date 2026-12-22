"""Sheets of sentences for volunteers to read aloud.

Every sheet is made from a seed, so it can be rebuilt exactly. No prompt holds a name, an account
number, a UPI ID or an OTP.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from .parse import amounts
from .speak import english, hindi, kannada

Group = Literal["plain", "fraction", "close", "mixed"]

# Pairs that sound or look close, or differ by a factor of ten.
CLOSE = [(60, 7), (250, 2500), (50, 55), (75, 50), (150, 1500), (2500, 25000), (79, 89), (39, 49), (29, 39), (69, 79), (125, 150),
         (1250, 1500), (175, 275), (13, 30), (15, 50), (19, 90), (700, 6000), (350, 3500)]
FRACTIONS = [125, 150, 175, 225, 250, 275, 350, 450, 550, 750, 1250, 1500, 1750, 2250, 2500, 3500, 4500, 5500, 7500, 12500, 125000,
             150000, 175000, 250000, 350000, 15000000, 25000000]

FRAMES = {
    "hi": ["{} rupaye bhej do", "mere account se {} rupaye transfer karo", "{} rupaye ka recharge karna hai", "bill {} rupaye ka hai",
           "kal tak {} rupaye chahiye"],
    "hi-native": ["{} रुपये भेज दो", "मेरे अकाउंट से {} रुपये ट्रांसफर करो", "{} रुपये का रिचार्ज करना है", "बिल {} रुपये का है",
                  "कल तक {} रुपये चाहिए"],
    "kn-native": ["{} ರೂಪಾಯಿ ಕಳಿಸು", "ನನ್ನ ಖಾತೆಯಿಂದ {} ರೂಪಾಯಿ ವರ್ಗಾಯಿಸು", "{} ರೂಪಾಯಿ ರೀಚಾರ್ಜ್ ಮಾಡಬೇಕು", "ಬಿಲ್ {} ರೂಪಾಯಿ ಆಗಿದೆ"],
    "mixed-hi": ["{} rupees bhej do", "UPI se {} rupees pay karo", "{} rupees ka refund aaya kya"],
    "mixed-kn": ["{} rupees kalisu", "UPI inda {} rupees pay maadu", "{} rupees refund aagide"],
}


@dataclass(frozen=True)
class Prompt:
    id: str
    language: str
    group: Group
    text: str
    rupees: int


def sheet(language: Literal["hi", "kn"], size: int = 40, seed: int = 1) -> list[Prompt]:
    """One volunteer's sheet, with equal shares of plain, fraction, close and mixed prompts."""
    if size < 4:
        raise ValueError("a sheet needs at least 4 prompts")
    rng = random.Random(f"{language}:{seed}")
    groups: tuple[Group, ...] = ("plain", "fraction", "close", "mixed")
    out: list[Prompt] = []
    used: set[str] = set()
    while len(out) < size:
        group = groups[len(out) % 4]
        rupees, phrase, frame = _pick(rng, language, group)
        text = frame.format(phrase)
        if text in used:
            continue
        found = amounts(text)
        if [a.value for a in found] != [rupees] or not found[0].clear:
            raise AssertionError(f"prompt does not read back as {rupees}: {text}")
        used.add(text)
        out.append(Prompt(f"{language}-{seed:04d}-{len(out) + 1:03d}", language, group, text, rupees))
    rng.shuffle(out)
    return out


def _pick(rng: random.Random, language: str, group: Group) -> tuple[int, str, str]:
    speak = hindi if language == "hi" else kannada
    if group == "mixed":
        rupees = rng.choice([rng.randrange(1, 10) * 100, rng.randrange(1, 100) * 1000, rng.randrange(1, 60) * 50])
        return rupees, english(rupees)[0], rng.choice(FRAMES[f"mixed-{language}"])
    frame = rng.choice(FRAMES[f"{language}-native"])
    if group == "fraction":
        choices = [r for r in FRACTIONS if len(speak(r, "native")) > 1]
        rupees = rng.choice(choices)
        return rupees, rng.choice(speak(rupees, "native")[1:]), frame
    rupees = rng.choice(rng.choice(CLOSE)) if group == "close" else rng.choice([rng.randrange(11, 100), rng.randrange(101, 1000), rng.randrange(1001, 100_000)])
    return rupees, speak(rupees, "native")[0], frame
