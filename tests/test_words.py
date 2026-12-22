from collections import defaultdict

import pytest

from dhaisau import amounts, english, hindi, kannada
from dhaisau.lexicon import HINDI, KANNADA, look_up
from dhaisau.text import clean, key

EVERYDAY = """the be to of and a in that have it for not on with he as you do at this but his by from they we say her she or an will my
all would there their what so up out if about who get which go me when make can like time no just him know take people into year your good
some could them see other than then now look only come its over think also back after use how our work well way even new want because any
these give day most us is are was were car tin base bass sat pain adult entry tara satellite sola tees bees tin assist""".split()


def test_a_hundred_words_each() -> None:
    assert len(HINDI) == len(KANNADA) == 100


def test_no_spelling_means_two_numbers() -> None:
    seen = defaultdict(set)
    for words in (HINDI, KANNADA):
        for value, forms in enumerate(words):
            for spelling in clean(" ".join(forms)).split():
                seen[key(spelling)].add(value)
    assert {k: v for k, v in seen.items() if len(v) > 1} == {}


def test_everyday_english_is_not_a_strong_number() -> None:
    strong = [w for w in EVERYDAY if (found := look_up(w)) and not found.weak and found.kind != "and"]
    assert strong == []


@pytest.mark.parametrize("numbers", [range(1, 10_000), range(10_000, 100_000, 13), range(100_000, 10**9, 7_654_321)])
def test_everything_we_say_we_also_hear(numbers: range) -> None:
    for n in numbers:
        for phrase in (*hindi(n), *hindi(n, "native"), *kannada(n), *kannada(n, "native"), *english(n)):
            found = amounts(f"{phrase} rupees")
            assert [a.value for a in found] == [n], phrase
            assert found[0].clear, phrase


def test_the_short_forms_people_use() -> None:
    assert "dhai sau" in hindi(250)
    assert "पौने दो हजार" in hindi(1750, "native")
    assert "ಎರಡೂವರೆ ಸಾವಿರ" in kannada(2500, "native")
    assert "fifteen hundred" in english(1500)


@pytest.mark.parametrize("bad", [0, -5, 10**9])
def test_amounts_we_cannot_say(bad: int) -> None:
    for speak in (hindi, kannada, english):
        with pytest.raises(ValueError, match="can only speak"):
            speak(bad)
