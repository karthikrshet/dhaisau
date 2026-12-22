"""Bring spellings together before looking them up."""

from __future__ import annotations

import re
import unicodedata

_DIGITS = {ord(c): str(i) for zero in "०೦" for i in range(10) for c in (chr(ord(zero) + i),)}
_JOINERS = re.compile("[\u200b-\u200d\ufeff]")
_LATIN = re.compile(r"[a-z]+")


def clean(text: str) -> str:
    """Lower case, one Unicode form, Western digits, no invisible joiners. Keeps the length readable."""
    text = unicodedata.normalize("NFC", _JOINERS.sub("", text)).lower().translate(_DIGITS)
    return text.replace("ँ", "ं").replace("\u093c", "")


def key(word: str) -> str:
    """A spelling-tolerant form of a Hindi or Kannada word written in English letters.

    There is no standard spelling: hazaar, hazar, hajaar and hajar are all common. Long and short
    vowels, doubled letters and a few consonant pairs are folded together. Indian scripts have
    standard spellings, so they are left alone.
    """
    if not _LATIN.fullmatch(word):
        return word
    for old, new in (("aa", "a"), ("ee", "i"), ("oo", "u"), ("ii", "i"), ("uu", "u"), ("chh", "ch"), ("w", "v"), ("z", "j")):
        word = word.replace(old, new)
    return re.sub(r"(.)\1+", r"\1", word)
