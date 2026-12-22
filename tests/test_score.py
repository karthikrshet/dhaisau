import json
from decimal import Decimal
from pathlib import Path

import pytest

from dhaisau import Outcome, score, summarise
from dhaisau.cli import main
from dhaisau.guard import figure
from dhaisau.prompts import sheet


@pytest.mark.parametrize(("heard", "outcome"), [
    ("ढाई सौ रुपये भेज दो", Outcome.RIGHT), ("dhai sau", Outcome.RIGHT), ("₹250 bhej do", Outcome.RIGHT), ("250 bhej do", Outcome.RIGHT), ("250 भेज दो", Outcome.RIGHT), ("250 ट्रांसफर कर दो", Outcome.RIGHT),
    ("dhai hazaar rupaye", Outcome.WRONG), ("bhej do", Outcome.MISSED), ("", Outcome.MISSED),
    ("do dhai sau", Outcome.UNCLEAR), ("ek sau pachblah rupaye", Outcome.UNCLEAR), ("two fifty", Outcome.RIGHT),
])
def test_outcomes(heard: str, outcome: Outcome) -> None:
    assert score(heard, 250).outcome is outcome


def test_a_wrong_amount_says_how_wrong() -> None:
    result = score("dhai hazaar rupaye", 250)
    assert (result.heard, result.times) == (2500, 10)
    assert score("dhai sau", 250).times is None


def test_words_missing_from_our_list_are_named_not_blamed() -> None:
    assert score("ek sau pachblah rupaye", 150).unknown == "pachblah"


def test_summary_keeps_the_kinds_apart() -> None:
    summary = summarise([score("dhai sau", 250), score("teen sau", 250), score("", 250), score("dhai sau", 250)])
    assert summary.total == 4
    assert summary.share(Outcome.RIGHT) == 0.5
    assert summary.share(Outcome.WRONG) == 0.25
    assert summarise([]).share(Outcome.RIGHT) == 0


def test_expected_must_be_positive() -> None:
    with pytest.raises(ValueError, match="above zero"):
        score("x", 0)


@pytest.mark.parametrize("language", ["hi", "kn"])
def test_prompt_sheets(language: str) -> None:
    prompts = sheet(language, 60, 3)  # type: ignore[arg-type]
    assert prompts == sheet(language, 60, 3)  # type: ignore[arg-type]
    assert prompts != sheet(language, 60, 4)  # type: ignore[arg-type]
    assert len({p.text for p in prompts}) == 60
    assert {p.group for p in prompts} == {"plain", "fraction", "close", "mixed"}
    assert all(score(p.text, p.rupees).outcome is Outcome.RIGHT for p in prompts)


def test_indian_commas() -> None:
    assert [figure(Decimal(v)) for v in ("5", "999", "1000", "125000", "10000000.5")] == ["₹5", "₹999", "₹1,000", "₹1,25,000", "₹1,00,00,000.50"]


def test_command_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["hear", "bhej", "do", "sau", "rupaye"]) == 0
    assert "₹200  (or ₹100: ask)" in capsys.readouterr().out
    assert main(["hear", "hello"]) == 1
    assert main(["say", "2500"]) == 0
    assert "ढाई हजार" in capsys.readouterr().out
    assert main(["prompts", "kn", "--size", "8"]) == 0
    assert len([json.loads(line) for line in capsys.readouterr().out.splitlines()][1:]) == 7
    file = tmp_path / "t.csv"
    file.write_text("transcript,rupees\ndhai sau,250\ndhai hazaar,250\n", encoding="utf-8")
    assert main(["score", str(file)]) == 0
    out = capsys.readouterr().out
    assert "line 3: wrong, expected ₹250, heard ₹2,500" in out
    assert "right 1 (50%)  wrong 1 (50%)" in out
    for bad in ("a,b\n1,2\n", "transcript,rupees\nx,abc\n"):
        file.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError, match=r"columns|not a number"):
            main(["score", str(file)])
