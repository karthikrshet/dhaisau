from decimal import Decimal

import pytest

from dhaisau import amounts


@pytest.mark.parametrize(("text", "rupees"), [
    # Fraction words
    ("dhai sau bhej do", 250), ("ढाई सौ रुपये भेज दो", 250), ("dedh sau", 150), ("sava lakh", 125_000), ("sava sau", 125),
    ("sava do sau", 225), ("paune do hazaar", 1750), ("paune sau rupaye", 75), ("saadhe teen hazaar", 3500), ("dedh crore", 15_000_000),
    ("teen hazaar dhai sau", 3250), ("aadha crore", 5_000_000), ("ಒಂದೂವರೆ ಲಕ್ಷ", 150_000), ("half a lakh", 50_000),
    ("two and a half lakh", 250_000),
    # Groups
    ("do lakh pachees hazaar paanch sau pachaas", 225_550), ("ಎರಡು ಸಾವಿರದ ಐನೂರ ಐವತ್ತು", 2550), ("ondu savirada innooru", 1200),
    ("one lakh twenty five thousand", 125_000), ("fifteen hundred", 1500), ("unnees sau", 1900), ("one hundred and fifty rupees", 150),
    ("do lakh crore", 2 * 10**12), ("sau rupaye", 100), ("a hundred rupees", 100),
    # Mixed languages
    ("five sau", 500), ("do thousand rupees", 2000), ("five hundred kalisu", 500), ("teen sau pachas rupees", 350),
    # Loose spelling
    ("hajar rupay", 1000), ("dhaai hazar", 2500), ("pachis sau", 2500), ("naanoora aivattaidu", 455),
    # Joined Kannada hundreds
    ("ನೂರೊಂದು", 101), ("ನೂರೈವತ್ತು ರೂಪಾಯಿ", 150), ("ಇನ್ನೂರೈವತ್ತು", 250), ("nooraivattu", 150),
    # Digits
    ("₹1,25,000.50", "125000.50"), ("Rs. 250/-", 250), ("5k", 5000), ("₹2.5L", 250_000), ("2 lakh 50 hazaar", 250_000),
    ("२५० रुपये", 250), ("೨೫೦ ರೂಪಾಯಿ", 250), ("250 rupaye 50 paise", "250.50"), ("pachaas paise", "0.50"),
])
def test_one_clear_amount(text: str, rupees: int | str) -> None:
    found = amounts(text)
    assert [a.value for a in found] == [Decimal(rupees)]
    assert found[0].clear


@pytest.mark.parametrize("text", [
    "", "please do it now", "teen log aaye", "dhai baje aana", "call me on 9876543210", "the OTP is 4521", "paanch minute ruko",
    "half an hour", "aap ke saath", "das percent", "५ किलो", "ಎರಡು ಗಂಟೆ", "I have a car and a cat", "do do do",
])
def test_not_money(text: str) -> None:
    assert amounts(text) == []


def test_weights_and_prices_in_one_sentence() -> None:
    assert [a.value for a in amounts("250 gram chini ke 40 rupaye")] == [40]


def test_two_amounts_stay_apart() -> None:
    assert [a.value for a in amounts("paanch sau nahi chhe sau")] == [500, 600]
    assert [a.value for a in amounts("ek sau do sau")] == [100, 200]


@pytest.mark.parametrize("text", ["bhej do sau rupaye", "भेज दो सौ रुपये", "transfer kar do hazaar rupaye"])
def test_do_after_a_verb_may_mean_give(text: str) -> None:
    found = amounts(text)[0]
    assert not found.clear
    assert found.value == 2 * found.other[0]


def test_ranges_are_not_guessed() -> None:
    found = amounts("do dhai sau rupaye")[0]
    assert (found.value, found.low, found.high, found.clear) == (None, 200, 250, False)


def test_shorthand_is_marked() -> None:
    found = amounts("two fifty rupees")[0]
    assert found.value == 250
    assert not found.clear


def test_an_unknown_word_before_the_rupees_is_never_ignored() -> None:
    found = amounts("ek sau blahblah rupaye")[0]
    assert found.unknown == "blahblah"
    assert not found.clear


def test_plain_numbers_only_when_asked_for() -> None:
    assert amounts("250 bhej do") == []
    assert [a.value for a in amounts("250 bhej do", bare=True)] == [250]
    assert amounts("9876543210", bare=True) == []


def test_long_and_strange_input_is_fine() -> None:
    assert amounts("₹" * 5000) == []
    assert len(amounts("ek sau rupaye. " * 2000)) == 2000
    assert amounts("sava paune saadhe and half \u200d\u200b 🙂 ,,, ...") == []
