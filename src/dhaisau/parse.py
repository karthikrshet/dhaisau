"""Find amounts of money in text, whatever mixture of languages it is in.

An amount is built the way it is said: a small number, a fraction word or digits, then a scale, then
a smaller group, and so on: "do lakh | pachees hazaar | paanch sau". Each scale must be smaller than
the one before, which is also how we know where one amount ends and the next begins.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction

from .lexicon import Word, look_up, split_hundreds
from .text import clean

_TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?|₹|%|[a-z\u0900-\u0963\u0970-\u097f\u0c80-\u0ce5]+|[.?!।;\n]")
_STOPS = set(".?!।;\n")
_AFTER_DIGITS = {"k": 1000, "l": 100_000, "cr": 10_000_000}
# Numbers followed by these are not money.
_UNITS = set("""% percent pratishat kg kilo kilos gram grams gm km kms kilometer metre meter litre liter ml minute minutes min mins
second seconds hour hours ghante ghanta din day days week weeks month months mahine saal year years baje bje am pm log people times
baar प्रतिशत फीसदी किलो ग्राम किलोमीटर मीटर लीटर मिनट सेकंड घंटे घंटा दिन महीने साल बजे लोग लोगों बार
ಶೇಕಡಾ ಕಿಲೋ ಗ್ರಾಂ ಕಿಲೋಮೀಟರ್ ಮೀಟರ್ ಲೀಟರ್ ನಿಮಿಷ ಗಂಟೆ ದಿನ ತಿಂಗಳು ವರ್ಷ ಜನ ಬಾರಿ""".split())
# "bhej do sau" is "send a hundred" or "send two hundred": after a verb, "do" may mean "give".
_VERBS = set("""bhej bhejo de kar dila la laa bata pay send transfer nikal daal dal jama
भेज दे कर दिला ला बता पे सेंड ट्रांसफर निकाल डाल जमा""".split())


@dataclass(frozen=True)
class Amount:
    """One amount. ``value`` is in rupees, and is None when the speaker gave a range."""

    value: Decimal | None
    words: str
    currency: bool = False
    """The word for rupees, or the sign, was there."""
    low: Decimal | None = None
    high: Decimal | None = None
    other: tuple[Decimal, ...] = ()
    """Other amounts the same words could mean."""
    informal: bool = False
    """Shorthand such as "two fifty" for 250."""
    unknown: str | None = None
    """A word we do not know stood between the number and the rupees, so part of it may be missing."""

    @property
    def clear(self) -> bool:
        """True when there is exactly one sensible reading. Do not pay without asking otherwise."""
        return self.value is not None and not self.other and not self.informal and self.unknown is None


@dataclass(frozen=True)
class _Token:
    text: str
    word: Word | None
    digits: Fraction | None
    glued: bool
    """No space before it, as in "5k"."""
    shown: str | None = None
    """What to show for a joined word that was taken apart: all of it once, then nothing."""


@dataclass(frozen=True)
class _Part:
    low: Fraction
    high: Fraction
    end: int
    informal: bool = False
    scaled: bool = False


def _tokens(text: str) -> list[_Token]:
    out: list[_Token] = []
    previous = -1
    for match in _TOKEN.finditer(clean(text)):
        part = match.group()
        glued = match.start() == previous
        previous = match.end()
        if part[0].isdigit():
            plain = part.rstrip(",").replace(",", "")
            out.append(_Token(part, None, Fraction(plain), glued))
        elif part == "." and out and out[-1].text in {"rs", "rupee", "रु", "ರೂ", "inr"}:
            continue
        elif glued and part in _AFTER_DIGITS and out and out[-1].digits is not None:
            out.append(_Token(part, Word("scale", Fraction(_AFTER_DIGITS[part]), "en"), None, True))
        else:
            word = look_up(part)
            joined = split_hundreds(part) if word is None else None
            for n, piece in enumerate(joined or (part,)):
                out.append(_Token(piece, word or look_up(piece), None, glued, (part if n == 0 else "") if joined else None))
    return out


class _Parser:
    def __init__(self, tokens: list[_Token]) -> None:
        self.tokens = tokens

    def word(self, i: int) -> Word | None:
        return self.tokens[i].word if 0 <= i < len(self.tokens) else None

    def text(self, i: int) -> str:
        return self.tokens[i].text if 0 <= i < len(self.tokens) else ""

    def kind(self, i: int) -> str:
        word = self.word(i)
        return word.kind if word else ""

    def small(self, i: int) -> tuple[Fraction, int, str] | None:
        """A plain number below 100, with English and Kannada "twenty | five" put together."""
        word = self.word(i)
        if word is None or word.kind != "number":
            return None
        following = self.word(i + 1)
        if (word.lang != "hi" and word.value >= 20 and word.value % 10 == 0 and following and following.kind == "number"
                and following.lang == word.lang and 0 < following.value < 10):
            return word.value + following.value, i + 2, word.lang
        return word.value, i + 1, word.lang

    def fraction(self, i: int) -> tuple[Fraction, int] | None:
        """sava, dedh, dhai, saadhe teen, paune do, onduvare, half a."""
        word = self.word(i)
        if word is None:
            return None
        if word.kind == "part":
            return word.value, i + 1
        if word.kind == "half":
            end = i + 2 if self.text(i + 1) in {"a", "an"} else i + 1
            return (word.value, end) if self.kind(end) == "scale" else None
        if word.kind in {"plus_quarter", "plus_half", "minus_quarter"}:
            sign = -1 if word.kind == "minus_quarter" else 1
            after = self.small(i + 1)
            digits = self.tokens[i + 1].digits if i + 1 < len(self.tokens) else None
            if after and after[0] > 0:
                return after[0] + sign * word.value, after[1]
            if digits is not None and 0 < digits < 100:
                return digits + sign * word.value, i + 2
            return None if word.kind == "plus_half" else (1 + sign * word.value, i + 1)
        return None

    def coefficient(self, i: int) -> _Part | None:
        """What stands before a scale."""
        if i >= len(self.tokens):
            return None
        digits = self.tokens[i].digits
        if digits is not None:
            return self.and_a_half(_Part(digits, digits, i + 1))
        fraction = self.fraction(i)
        if fraction:
            return _Part(fraction[0], fraction[0], fraction[1])
        word = self.word(i)
        if word and word.kind == "hundreds":
            rest = self.small(i + 1)
            value = word.value + (rest[0] if rest else 0)
            return _Part(value, value, rest[1] if rest else i + 1, scaled=True)
        first = self.small(i)
        if first is None:
            return None
        value, end, lang = first
        following = self.small(end)
        if lang == "en" and following and following[2] == "en" and 0 < value < 100 and following[0] >= 10:
            total = value * 100 + following[0]  # "two fifty", "twelve seventy five"
            return _Part(total, total, following[1], informal=True)
        if lang == "hi":  # "do dhai sau", "das pandrah hazaar"
            top = self.fraction(end) or (following[:2] if following and following[2] == "hi" else None)
            if top and value < top[0] and self.kind(top[1]) in {"scale", "rupee"}:
                return _Part(value, top[0], top[1])
        return self.and_a_half(_Part(value, value, end))

    def and_a_half(self, part: _Part) -> _Part:
        i = part.end
        if self.kind(i) == "and":
            i += 1
            if self.text(i) == "a":
                i += 1
            if self.kind(i) == "half":
                return replace(part, low=part.low + Fraction(1, 2), high=part.high + Fraction(1, 2), end=i + 1)
        return part

    def number(self, i: int) -> _Part | None:
        """A whole amount without its currency."""
        low = high = Fraction(0)
        last: Fraction | None = None
        informal = scaled = False
        end = i
        while True:
            start = end + 1 if last is not None and self.kind(end) == "and" else end
            part = self.coefficient(start)
            if part is None and last is None:
                begin = start + 1 if self.text(start) in {"a", "an"} else start
                if self.kind(begin) == "scale":  # "sau rupaye", "a lakh"
                    part = _Part(Fraction(1), Fraction(1), begin)
            if part is None:
                break
            a, b, j = part.low, part.high, part.end
            has_scale = part.scaled
            word = self.word(j)
            if word and word.kind == "scale" and word.value == 100 and b < 100:
                a, b, j, has_scale = a * 100, b * 100, j + 1, True
                k = j + 1 if self.kind(j) == "and" else j
                rest = self.small(k)
                if rest and not self.starts_group(rest[1], k, last):
                    a, b, j = a + rest[0], b + rest[0], rest[1]
                word = self.word(j)
            if word and word.kind == "scale" and word.value > 100:
                scale = word.value
                if last is not None and (scale >= last or b >= last / scale):
                    break
                a, b, j, has_scale = a * scale, b * scale, j + 1, True
                while (bigger := self.word(j)) and bigger.kind == "scale" and bigger.value > scale and last is None:
                    a, b, scale, j = a * bigger.value, b * bigger.value, bigger.value, j + 1  # "do lakh crore"
            else:
                scale = Fraction(1)
                if last is not None and b >= last:
                    break
            low, high, end = low + a, high + b, j
            informal, scaled = informal or part.informal, scaled or has_scale
            last = scale
            if scale == 1:
                break
        return None if last is None else _Part(low, high, end, informal, scaled)

    def starts_group(self, end: int, start: int, last: Fraction | None) -> bool:
        """In "ek sau | do sau" the second number belongs to its own hundred, not to the first."""
        return self.kind(end) == "scale" and (self.word(end) or Word("scale", Fraction(0), "hi")).value == 100 and start < end

    def amount(self, i: int, bare: bool) -> tuple[Amount, int] | None:
        begin = i
        currency = self.kind(i) == "rupee"
        if currency:
            i += 1
        part = self.number(i)
        if part is None:
            return None
        end = part.end
        low, high = part.low, part.high
        if self.kind(end) == "paise" and part.low < 100 and not part.scaled and not currency:
            return self.build(low / 100, high / 100, begin, end + 1, True, part.informal), end + 1
        if self.kind(end) == "rupee":
            currency = True
            end += 1
            k = end + 1 if self.kind(end) == "and" else end
            paise = self.coefficient(k)
            if paise and self.kind(paise.end) == "paise" and paise.high < 100:
                low, high, end = low + paise.low / 100, high + paise.high / 100, paise.end + 1
        if not currency:
            tokens = self.tokens[begin:end]
            if self.text(end) in _UNITS or (not part.scaled and not bare):
                return None
            if not part.scaled and end == begin + 1 and self.text(begin) in {"do", "दो"} and self.text(begin - 1) in _VERBS:
                return None  # "250 bhej do": here "do" is "give"
            if not part.scaled and all(t.word is not None and (t.word.weak or t.word.kind != "number") for t in tokens):
                return None
            digits = tokens[0].text if tokens[0].digits is not None else ""
            if not part.scaled and (len(digits.replace(",", "").split(".")[0]) >= 9 or (len(digits) > 1 and digits[0] == "0" and digits[1] != ".")):
                return None  # a phone number, an account number or a code
        found = self.build(low, high, begin, end, currency, part.informal)
        if not currency and end < len(self.tokens):
            after = self.tokens[end]
            if after.word is None and after.digits is None and after.text not in _STOPS and self.kind(end + 1) == "rupee":
                return replace(found, unknown=after.text, currency=True), end + 2
        return found, end

    def build(self, low: Fraction, high: Fraction, begin: int, end: int, currency: bool, informal: bool) -> Amount:
        words = " ".join(filter(None, (t.text if t.shown is None else t.shown for t in self.tokens[begin:end])))
        if low != high:
            return Amount(None, words, currency, _money(low), _money(high), informal=informal)
        other: tuple[Decimal, ...] = ()
        first = begin + 1 if self.kind(begin) == "rupee" else begin
        if self.text(first) in {"do", "दो"} and self.text(first - 1) in _VERBS and self.kind(first + 1) == "scale":
            without = self.number(first + 1)
            if without and without.low == without.high:
                other = (_money(without.low),)
        return Amount(_money(low), words, currency, other=other, informal=informal)


def _money(value: Fraction) -> Decimal:
    return (Decimal(value.numerator) / Decimal(value.denominator)).quantize(Decimal("0.01")).normalize() + Decimal(0)


def amounts(text: str, *, bare: bool = False) -> list[Amount]:
    """Every amount in ``text``, in order.

    A number counts as money when it has a currency word or a scale such as "sau" or "lakh". Pass
    ``bare=True`` to accept plain numbers too, for example when a transcript says "250 bhej do".
    """
    parser = _Parser(_tokens(text))
    out: list[Amount] = []
    i = 0
    while i < len(parser.tokens):
        found = None if parser.text(i) in _STOPS else parser.amount(i, bare)
        if found:
            out.append(found[0])
            i = found[1]
        else:
            i += 1
    return out
