"""Every number word we know, in one table.

The first spelling of each word is the one used when speaking. The rest are other spellings people
and speech systems write. Spellings in English letters are also matched loosely, see ``text.key``.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from typing import Literal

from .text import clean, key

Kind = Literal["number", "hundreds", "scale", "plus_quarter", "plus_half", "minus_quarter", "part", "half", "and", "rupee", "paise"]
Lang = Literal["hi", "kn", "en"]


@dataclass(frozen=True)
class Word:
    kind: Kind
    value: Fraction
    lang: Lang
    weak: bool = False
    """True when the same spelling is an everyday word, such as "do", "teen" or "saath"."""


# 0 to 99. Hindi has its own word for each.
HINDI: list[tuple[str, str]] = [
    ("शून्य", "shunya zero"), ("एक", "ek"), ("दो", "do"), ("तीन", "teen"), ("चार", "chaar"), ("पांच", "paanch"),
    ("छह छः छे छ छै", "chhe chhah cheh"), ("सात", "saat"), ("आठ", "aath"), ("नौ", "nau"),
    ("दस", "das dus"), ("ग्यारह", "gyarah gyara"), ("बारह", "barah bara"), ("तेरह", "terah tera"), ("चौदह", "chaudah chauda"),
    ("पंद्रह पन्द्रह", "pandrah pandra"), ("सोलह", "solah sola"), ("सत्रह सतरह", "satrah satra"),
    ("अठारह अट्ठारह", "atharah athara"), ("उन्नीस", "unnees unnis"),
    ("बीस", "bees"), ("इक्कीस", "ikkees"), ("बाईस बाइस", "baees bais"), ("तेईस तेइस", "teis"), ("चौबीस", "chaubees"),
    ("पच्चीस", "pachchees pachees"), ("छब्बीस", "chhabbees"), ("सत्ताईस सत्ताइस", "sattaees sattais"),
    ("अट्ठाईस अठ्ठाईस अट्ठाइस", "atthaees atthais"), ("उनतीस उन्तीस", "untees"),
    ("तीस", "tees"), ("इकतीस इकत्तीस", "ikattees iktees"), ("बत्तीस", "battees"), ("तैंतीस तेंतीस", "taintees tentees"),
    ("चौंतीस", "chauntees"), ("पैंतीस", "paintees"), ("छत्तीस", "chhattees"), ("सैंतीस", "saintees"), ("अड़तीस", "adtees"),
    ("उनतालीस उन्तालीस", "untaalees"),
    ("चालीस", "chaalees"), ("इकतालीस", "iktaalees"), ("बयालीस", "bayaalees"), ("तैंतालीस तेंतालीस", "taintaalees"),
    ("चौवालीस चवालीस चौंतालीस", "chauvaalees chavaalees chauntaalees"), ("पैंतालीस", "paintaalees"), ("छियालीस", "chhiyaalees"),
    ("सैंतालीस", "saintaalees"), ("अड़तालीस", "adtaalees"), ("उनचास", "unchaas"),
    ("पचास", "pachaas"), ("इक्यावन", "ikyaavan"), ("बावन", "baavan"), ("तिरपन तिरेपन", "tirpan"), ("चौवन चव्वन", "chauvan"),
    ("पचपन", "pachpan"), ("छप्पन", "chhappan"), ("सत्तावन", "sattaavan"), ("अट्ठावन अठावन", "atthaavan"), ("उनसठ", "unsath"),
    ("साठ", "saath"), ("इकसठ", "iksath"), ("बासठ", "baasath"), ("तिरसठ तिरेसठ", "tirsath"), ("चौंसठ चौसठ", "chaunsath"),
    ("पैंसठ", "painsath"), ("छियासठ छयासठ", "chhiyaasath chhayaasath"), ("सड़सठ सरसठ", "sadsath sarsath"), ("अड़सठ", "adsath"), ("उनहत्तर", "unhattar"),
    ("सत्तर", "sattar"), ("इकहत्तर", "ikhattar"), ("बहत्तर", "bahattar"), ("तिहत्तर", "tihattar"), ("चौहत्तर", "chauhattar"),
    ("पचहत्तर", "pachhattar"), ("छिहत्तर", "chhihattar"), ("सतहत्तर", "satahattar"), ("अठहत्तर", "athahattar"),
    ("उन्यासी उनासी", "unyaasi unaasi"),
    ("अस्सी", "assi"), ("इक्यासी", "ikyaasi"), ("बयासी", "bayaasi"), ("तिरासी", "tiraasi"), ("चौरासी", "chauraasi"),
    ("पचासी", "pachaasi"), ("छियासी", "chhiyaasi"), ("सत्तासी सतासी", "sattaasi"), ("अट्ठासी अठासी", "atthaasi"),
    ("नवासी", "navaasi"),
    ("नब्बे", "nabbe"), ("इक्यानवे इक्यानबे", "ikyaanve ikyaanbe"), ("बानवे बानबे", "baanve baanbe"),
    ("तिरानवे तिरानबे", "tiraanve tiraanbe"), ("चौरानवे चौरानबे", "chauraanve chauraanbe"),
    ("पचानवे पंचानवे पचानबे पंचानबे", "pachaanve panchaanve pachaanbe"), ("छियानवे छियानबे", "chhiyaanve chhiyaanbe"),
    ("सत्तानवे सत्तानबे", "sattaanve sattaanbe"), ("अट्ठानवे अठानवे अट्ठानबे", "atthaanve atthaanbe"),
    ("निन्यानवे निन्यानबे", "ninyaanve ninyaanbe"),
]

# Kannada is regular above twenty: the ten drops its last vowel and the unit joins on.
_KANNADA_LOW: list[tuple[str, str]] = [
    ("ಸೊನ್ನೆ", "sonne"), ("ಒಂದು", "ondu"), ("ಎರಡು", "eradu"), ("ಮೂರು", "mooru"), ("ನಾಲ್ಕು", "naalku"), ("ಐದು", "aidu"),
    ("ಆರು", "aaru"), ("ಏಳು", "elu"), ("ಎಂಟು", "entu"), ("ಒಂಬತ್ತು ಒಂಭತ್ತು", "ombattu"), ("ಹತ್ತು", "hattu"),
    ("ಹನ್ನೊಂದು", "hannondu"), ("ಹನ್ನೆರಡು", "hanneradu"), ("ಹದಿಮೂರು", "hadimooru"), ("ಹದಿನಾಲ್ಕು", "hadinaalku"),
    ("ಹದಿನೈದು", "hadinaidu"), ("ಹದಿನಾರು", "hadinaaru"), ("ಹದಿನೇಳು", "hadinelu"), ("ಹದಿನೆಂಟು", "hadinentu"),
    ("ಹತ್ತೊಂಬತ್ತು ಹತ್ತೊಂಭತ್ತು", "hattombattu"),
]
_KANNADA_TENS = [("ಇಪ್ಪತ್ತು", "ippattu"), ("ಮೂವತ್ತು", "moovattu"), ("ನಲವತ್ತು", "nalavattu"), ("ಐವತ್ತು", "aivattu"),
                 ("ಅರವತ್ತು", "aravattu"), ("ಎಪ್ಪತ್ತು", "eppattu"), ("ಎಂಬತ್ತು ಎಂಭತ್ತು", "embattu"), ("ತೊಂಬತ್ತು ತೊಂಭತ್ತು", "tombattu")]
_KANNADA_JOINED = [("ೊಂದು", "ondu"), ("ೆರಡು", "eradu"), ("ಮೂರು", "amooru"), ("ನಾಲ್ಕು", "anaalku"), ("ೈದು", "aidu"),
                   ("ಾರು", "aaru"), ("ೇಳು", "elu"), ("ೆಂಟು", "entu"), ("ೊಂಬತ್ತು", "ombattu")]


def _kannada() -> list[tuple[str, str]]:
    words = list(_KANNADA_LOW)
    for script, latin in _KANNADA_TENS:
        stems = [ten.removesuffix("ು") for ten in script.split()]
        words.append((" ".join([script, *stems, *(stem + "್" for stem in stems)]), latin))
        for unit, (tail, sound) in enumerate(_KANNADA_JOINED, 1):
            forms = [ten.removesuffix("ು") + tail for ten in script.split()]
            sounds = [latin.removesuffix("u") + sound]
            forms += [f"{stem}್{_KANNADA_LOW[unit][0].split()[0]}" for stem in stems]
            if unit in (3, 4):  # both ippatta-mooru and ippat-mooru are said
                forms += [ten.removesuffix("್ತು") + "್" + tail for ten in script.split()]
                sounds += [latin.removesuffix("tu") + sound[1:], latin.removesuffix("u") + sound[1:]]
            words.append((" ".join(forms), " ".join(sounds)))
    return words


KANNADA = _kannada()
# 100 to 900. Before another number the last vowel changes: ಇನ್ನೂರ ಐವತ್ತು.
KANNADA_HUNDREDS: list[tuple[str, str]] = [
    ("ನೂರು", "nooru"), ("ಇನ್ನೂರು", "innooru"), ("ಮುನ್ನೂರು", "munnooru"), ("ನಾನೂರು ನಾನ್ನೂರು ನಾಲ್ಕುನೂರು ನಾಲ್ನೂರು", "naanooru naalkunooru naalnooru"),
    ("ಐನೂರು ಐದುನೂರು ಐದ್ನೂರು", "ainooru aidunooru aidnooru"), ("ಆರುನೂರು ಆರ್ನೂರು ಆರನೂರು", "aarunooru aarnooru"),
    ("ಏಳುನೂರು ಏಳ್ನೂರು ಏಳನೂರು", "elunooru elnooru"), ("ಎಂಟುನೂರು ಎಂಟ್ನೂರು ಎಂಟನೂರು", "entunooru entnooru"),
    ("ಒಂಬೈನೂರು ಒಂಬತ್ತುನೂರು ಒಂಭೈನೂರು", "ombainooru ombattunooru"),
]
# One and a half up to ten and a half.
KANNADA_HALVES: list[tuple[str, str]] = [
    ("ಒಂದೂವರೆ ಒಂದುವರೆ", "onduvare"), ("ಎರಡೂವರೆ ಎರಡುವರೆ", "eraduvare"), ("ಮೂರೂವರೆ ಮೂರುವರೆ", "mooruvare"),
    ("ನಾಲ್ಕೂವರೆ ನಾಲ್ಕುವರೆ", "naalkuvare"), ("ಐದೂವರೆ ಐದುವರೆ", "aiduvare"), ("ಆರೂವರೆ ಆರುವರೆ", "aaruvare"),
    ("ಏಳೂವರೆ ಏಳುವರೆ", "eluvare"), ("ಎಂಟೂವರೆ ಎಂಟುವರೆ", "entuvare"), ("ಒಂಬತ್ತೂವರೆ ಒಂಬತ್ತುವರೆ", "ombattuvare"),
    ("ಹತ್ತೂವರೆ ಹತ್ತುವರೆ", "hattuvare"),
]

ENGLISH = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
           "seventeen eighteen nineteen").split()
ENGLISH_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()

_OTHER: list[tuple[str, Kind, Fraction, Lang]] = [
    ("सौ sau sou", "scale", Fraction(100), "hi"),
    ("हजार हज़ार hazaar hajaar", "scale", Fraction(1000), "hi"),
    ("लाख lakh laakh lac", "scale", Fraction(100_000), "hi"),
    ("करोड़ करोड karod", "scale", Fraction(10_000_000), "hi"),
    ("अरब", "scale", Fraction(1_000_000_000), "hi"),
    ("ಸಾವಿರ ಸಾವಿರದ ಸಾವ್ರ saavira saavirada", "scale", Fraction(1000), "kn"),
    ("ಲಕ್ಷ ಲಕ್ಷದ laksha lakshada", "scale", Fraction(100_000), "kn"),
    ("ಕೋಟಿ ಕೋಟಿಯ koti kotiya", "scale", Fraction(10_000_000), "kn"),
    ("hundred हंड्रेड ಹಂಡ್ರೆಡ್", "scale", Fraction(100), "en"),
    ("thousand थाउजेंड थाउज़ेंड ತೌಸಂಡ್ ಥೌಸಂಡ್", "scale", Fraction(1000), "en"),
    ("lakhs lacs", "scale", Fraction(100_000), "en"),
    ("million", "scale", Fraction(1_000_000), "en"),
    ("crore crores", "scale", Fraction(10_000_000), "en"),
    ("सवा sava savaa", "plus_quarter", Fraction(1, 4), "hi"),
    ("साढ़े साढे saadhe saadhey sadhe", "plus_half", Fraction(1, 2), "hi"),
    ("पौने पौना paune pauna", "minus_quarter", Fraction(1, 4), "hi"),
    ("डेढ़ डेढ dedh dedhh derh", "part", Fraction(3, 2), "hi"),
    ("ढाई ढाइ अढ़ाई dhai dhaai dhaee adhai", "part", Fraction(5, 2), "hi"),
    ("आधा आधे aadha aadhe adha", "part", Fraction(1, 2), "hi"),
    ("ಅರ್ಧ ardha", "part", Fraction(1, 2), "kn"),
    ("ಕಾಲು kaalu", "part", Fraction(1, 4), "kn"),
    ("ಮುಕ್ಕಾಲು mukkaalu", "part", Fraction(3, 4), "kn"),
    ("half", "half", Fraction(1, 2), "en"),
    ("and", "and", Fraction(0), "en"),
    ("₹ rs inr rupee rupees रुपये रुपए रुपया रुपयों रुपयो रुपै रुपय रूपये रूपए रूपया रु रू rupaye rupay rupaya rupiya rupe rupaiya rupiah",
     "rupee", Fraction(1), "hi"),
    ("ರೂಪಾಯಿ ರೂಪಾಯಿಗಳು ರುಪಾಯಿ ರೂ ರೂಪಾಯಿಯನ್ನು roopaayi rupaayi rupai", "rupee", Fraction(1), "kn"),
    ("paise paisa पैसे पैसा ಪೈಸೆ", "paise", Fraction(1, 100), "hi"),
]

# Everyday words that look like numbers once spelling is loose, or even before.
WEAK = {"do", "teen", "saat", "saath", "das", "dus", "bees", "tees", "sola", "tera", "bara", "nau", "zero", "one", "elu", "sou"}
# English words that must never be read as an Indian number word just because the spelling is close.
NOT_NUMBERS = {"tin", "tins", "sat", "bis", "car", "bass", "base", "bee", "pain", "adult", "entry", "moor", "tara", "satara"}


_VOWEL_SIGNS = {"ಾ": "ಆ", "ಿ": "ಇ", "ೀ": "ಈ", "ು": "ಉ", "ೆ": "ಎ", "ೇ": "ಏ", "ೈ": "ಐ", "ೊ": "ಒ", "ೋ": "ಓ"}


@cache
def split_hundreds(word: str) -> tuple[str, str] | None:
    """Kannada joins a hundred to what follows: ನೂರೊಂದು is ನೂರು + ಒಂದು. Take such a word apart."""
    if "ನೂರ" in word:
        cut = word.index("ನೂರ") + len("ನೂರ")
        head, rest = word[:cut], word[cut:]
        choices = [rest, "ಅ" + rest]
        if rest[:1] in _VOWEL_SIGNS:
            choices += [_VOWEL_SIGNS[rest[0]] + rest[1:], rest[1:]]
        elif rest[:1] == "್":
            choices.append(rest[1:])
    else:
        loose = key(word)
        cut = loose.find("nur") + 3
        if cut < 3:
            return None
        head, rest = loose[:cut] + "u", loose[cut:]
        choices = [rest, "a" + rest, rest.removeprefix("a")]
    known = table()
    first = known.get(head)
    for choice in choices:
        second = known.get(choice)
        if first and first.kind == "hundreds" and second and second.kind == "number" and second.lang == "kn" and second.value > 0:
            return head, choice
    return None


@cache
def table() -> dict[str, Word]:
    """Every known spelling. Exact spellings win over loose ones."""
    exact: dict[str, Word] = {}
    loose: dict[str, Word] = {}

    def add(spellings: str, kind: Kind, value: Fraction, lang: Lang) -> None:
        for spelling in clean(spellings).split():
            word = Word(kind, value, lang, spelling in WEAK)
            exact.setdefault(spelling, word)
            if lang != "en" and key(spelling) not in NOT_NUMBERS:
                loose.setdefault(key(spelling), word)

    for value, name in enumerate(ENGLISH):
        add(name, "number", Fraction(value), "en")
    for i, name in enumerate(ENGLISH_TENS):
        add(name, "number", Fraction(20 + 10 * i), "en")
    for value, forms in enumerate(HINDI):
        add(" ".join(forms), "number", Fraction(value), "hi")
    for value, forms in enumerate(KANNADA):
        add(" ".join(forms), "number", Fraction(value), "kn")
    for i, forms in enumerate(KANNADA_HUNDREDS, 1):
        for spelling in " ".join(forms).split():
            stem = spelling.removesuffix("ು") if spelling[-1] == "ು" else spelling.removesuffix("u")
            tails = ("ು", "", "ಾ") if spelling[-1] == "ು" else ("u", "a", "aa")
            add(" ".join(stem + tail for tail in tails), "hundreds", Fraction(100 * i), "kn")
    for i, forms in enumerate(KANNADA_HALVES, 1):
        add(" ".join(forms), "part", Fraction(2 * i + 1, 2), "kn")
    for spellings, kind, fraction, lang in _OTHER:
        add(spellings, kind, fraction, lang)
    return loose | exact


def look_up(word: str) -> Word | None:
    """Find a cleaned word. English spellings must match exactly."""
    known = table()
    found = known.get(word)
    if found is None and word not in NOT_NUMBERS:
        found = known.get(key(word))
        if found is not None and found.lang == "en":
            return None
    return found
