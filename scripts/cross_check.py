"""Compare our word lists with AI4Bharat's independent library, so that one wrong list cannot check itself.

    pip install indic-numtowords && python scripts/cross_check.py

It fails if we read any of their numbers differently, apart from their three known slips in Kannada:
83 is written with the word for 82, some words are cut off after "ನೂ", and a last 7 is written twice.
"""

import random
import sys

from indic_numtowords import num2words

from dhaisau import amounts

random.seed(1)
NUMBERS = [*range(1, 1000), *(random.randrange(1000, 10**8) for _ in range(3000))]


def their_slip(number: int, text: str) -> bool:
    has_83 = any(int(group) % 100 == 83 for group in (number % 1000, number // 1000 % 100, number // 100_000 % 100, number // 10**7))
    return has_83 or text.endswith("ಯೋಳು") or any(word.endswith("ನೂ") for word in text.split())


failed = 0
for language, rupees in (("hi", "रुपये"), ("kn", "ರೂಪಾಯಿ")):
    same = slips = 0
    for number in NUMBERS:
        said = num2words(number, lang=language)
        text = said if isinstance(said, str) else said[0]
        found = amounts(f"{text} {rupees}")
        if [a.value for a in found] == [number] and found[0].clear:
            same += 1
        elif language == "kn" and their_slip(number, text):
            slips += 1
        else:
            failed += 1
            print(f"{number}: {text} -> {found}")
    print(f"{language}: {same} the same, {slips} known slips in theirs")
sys.exit(1 if failed else 0)
