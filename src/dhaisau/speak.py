"""List the ways an amount is really said. Used to write prompts and to test the parser."""

from __future__ import annotations

from fractions import Fraction
from typing import Literal

from .lexicon import ENGLISH, ENGLISH_TENS, HINDI, KANNADA, KANNADA_HALVES, KANNADA_HUNDREDS

Script = Literal["native", "latin"]
MOST = 10**9

_HINDI_SCALES = [(10_000_000, "करोड़", "karod"), (100_000, "लाख", "lakh"), (1000, "हजार", "hazaar"), (100, "सौ", "sau")]
_KANNADA_SCALES = [(10_000_000, "ಕೋಟಿ", "koti"), (100_000, "ಲಕ್ಷ", "laksha"), (1000, "ಸಾವಿರ", "saavira")]
_KANNADA_BEFORE_MORE = {"ಕೋಟಿ": "ಕೋಟಿಯ", "ಲಕ್ಷ": "ಲಕ್ಷದ", "ಸಾವಿರ": "ಸಾವಿರದ", "koti": "kotiya", "laksha": "lakshada", "saavira": "saavirada"}
_ENGLISH_SCALES = [(10_000_000, "crore"), (100_000, "lakh"), (1000, "thousand"), (100, "hundred")]


def _first(entry: tuple[str, str], script: Script) -> str:
    return entry[0 if script == "native" else 1].split()[0]


def _scales(scales: list[tuple[int, str, str]], script: Script) -> list[tuple[int, str]]:
    return [(size, native if script == "native" else latin) for size, native, latin in scales]


def _check(rupees: int) -> None:
    if not 0 < rupees < MOST:
        raise ValueError(f"can only speak whole amounts from 1 to {MOST - 1}, not {rupees}")


def hindi(rupees: int, script: Script = "latin") -> list[str]:
    """The full form first, then the shorter forms with dedh, dhai, sava, saadhe and paune."""
    _check(rupees)
    words: list[str] = []
    rest = rupees
    for size, name in _scales(_HINDI_SCALES, script):
        count, rest = divmod(rest, size)
        if count:
            words += [_first(HINDI[count], script), name]
    if rest:
        words.append(_first(HINDI[rest], script))
    out = [" ".join(words)]
    dedh, dhai, sava, saadhe, paune = ("डेढ़ ढाई सवा साढ़े पौने" if script == "native" else "dedh dhai sava saadhe paune").split()
    for size, name in _scales(_HINDI_SCALES, script):
        times = Fraction(rupees, size)
        whole, part = times.numerator // times.denominator, times % 1
        if times > (10 if size == 100 else 99) or (part == 0) or part.denominator not in (2, 4):
            continue
        if times == Fraction(3, 2):
            said = dedh
        elif times == Fraction(5, 2):
            said = dhai
        elif times == Fraction(5, 4):
            said = sava
        elif whole >= 3 and part == Fraction(1, 2):
            said = f"{saadhe} {_first(HINDI[whole], script)}"
        elif whole >= 2 and part == Fraction(1, 4):
            said = f"{sava} {_first(HINDI[whole], script)}"
        elif whole >= 1 and part == Fraction(3, 4):
            said = f"{paune} {_first(HINDI[whole + 1], script)}"
        else:
            continue
        out.append(f"{said} {name}")
    if 1100 <= rupees <= 1900 and rupees % 100 == 0:
        out.append(f"{_first(HINDI[rupees // 100], script)} {'सौ' if script == 'native' else 'sau'}")
    return out


def kannada(rupees: int, script: Script = "latin") -> list[str]:
    """The full form first, then the shorter form with onduvare, eraduvare and so on."""
    _check(rupees)

    def below_thousand(n: int) -> list[str]:
        hundreds, rest = divmod(n, 100)
        words = []
        if hundreds:
            word = _first(KANNADA_HUNDREDS[hundreds - 1], script)
            words.append(word if not rest else word.removesuffix("ು") if script == "native" else word.removesuffix("u") + "a")
        if rest:
            words.append(_first(KANNADA[rest], script))
        return words

    words: list[str] = []
    rest = rupees
    for size, name in _scales(_KANNADA_SCALES, script):
        count, rest = divmod(rest, size)
        if count:
            words += [*below_thousand(count), _KANNADA_BEFORE_MORE[name] if rest else name]
    out = [" ".join(words + below_thousand(rest))]
    for size, name in _scales(_KANNADA_SCALES, script):
        times = Fraction(rupees, size)
        if times.denominator == 2 and 1 < times < 11:
            out.append(f"{_first(KANNADA_HALVES[times.numerator // 2 - 1], script)} {name}")
    return out


def english(rupees: int) -> list[str]:
    """Indian English: lakhs and crores, then "and a half" and "fifteen hundred"."""
    _check(rupees)

    def below_hundred(n: int) -> str:
        if n < 20:
            return ENGLISH[n]
        return ENGLISH_TENS[n // 10 - 2] + (f" {ENGLISH[n % 10]}" if n % 10 else "")

    words: list[str] = []
    rest = rupees
    for value, name in _ENGLISH_SCALES:
        count, rest = divmod(rest, value)
        if count:
            words += [below_hundred(count), name]
    if rest:
        words.append(below_hundred(rest))
    out = [" ".join(words)]
    for value, name in _ENGLISH_SCALES[:3]:
        times = Fraction(rupees, value)
        if times.denominator == 2 and 1 < times < 100:
            out.append(f"{below_hundred(times.numerator // 2)} and a half {name}")
    if 1100 <= rupees <= 1900 and rupees % 100 == 0:
        out.append(f"{below_hundred(rupees // 100)} hundred")
    return out
