"""Never pay an amount that the caller has not confirmed.

The guard sits between speech recognition and payment. It reads the amount back and pays only after a plain yes to
exactly that amount. Everything else, including silence, noise, "hmm" and "yes, no wait", means ask again.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Literal

from .parse import Amount, amounts
from .speak import english, hindi, kannada
from .text import clean

Language = Literal["hi", "kn", "en"]
_YES = set("""yes yeah yep correct right ok okay confirm confirmed haan haanji han ha ji sahi theek thik bilkul houdu haudu howdu sari sariyagide
हां हाँ हा जी सही ठीक बिल्कुल यस ओके ಹೌದು ಸರಿ ಸರಿಯಾಗಿದೆ ಹೂಂ ಯೆಸ್ ಓಕೆ""".split())
_NO = set("""no nope not wrong cancel stop wait dont never nahi nahin nai na mat galat ruko ruk band beda illa alla tappu nillisi nillu
नहीं नही ना न मत गलत रुको रुक बंद कैंसल नो ಬೇಡ ಇಲ್ಲ ಅಲ್ಲ ತಪ್ಪು ನಿಲ್ಲಿಸಿ ನಿಲ್ಲು ಕ್ಯಾನ್ಸಲ್ ನೋ""".split())
# Words that may stand beside a yes without changing it. Anything else makes the yes unclear.
_FILLER = set("""hai he please do kar karo kardo kariye bhej bhejo bhejiye de dijiye sir madam that is its thats maadi madi kalisi kalisu pay send it go ahead
है प्लीज कर करो कीजिए भेज भेजो दो दे दीजिए ಮಾಡಿ ಕಳಿಸಿ ಕಳಿಸು ಪ್ಲೀಸ್ ಸರ್""".split())

_SAY = {
    "hi": {"which": "कितने रुपये?", "confirm": "{words}, यानी {figure}। भेज दूँ? हाँ या नहीं?", "choose": "{options}? पूरी रकम बोलिए।",
           "paid": "{figure} भेज दिए।", "stop": "ठीक है, कुछ नहीं भेजा।", "over": "{figure} सीमा से ज़्यादा है। कुछ नहीं भेजा।",
           "unsure": "भुगतान हुआ या नहीं, पक्का नहीं है। दोबारा भेजने से पहले जांच लें।", "or": " या "},
    "kn": {"which": "ಎಷ್ಟು ರೂಪಾಯಿ?", "confirm": "{words}, ಅಂದರೆ {figure}. ಕಳಿಸಲಾ? ಹೌದು ಅಥವಾ ಬೇಡ?", "choose": "{options}? ಪೂರ್ತಿ ಮೊತ್ತ ಹೇಳಿ.",
           "paid": "{figure} ಕಳಿಸಿದೆ.", "stop": "ಸರಿ, ಏನೂ ಕಳಿಸಿಲ್ಲ.", "over": "{figure} ಮಿತಿಗಿಂತ ಹೆಚ್ಚು. ಏನೂ ಕಳಿಸಿಲ್ಲ.",
           "unsure": "ಹಣ ಹೋಯಿತೋ ಇಲ್ಲವೋ ಖಚಿತವಿಲ್ಲ. ಮತ್ತೆ ಕಳಿಸುವ ಮೊದಲು ನೋಡಿ.", "or": " ಅಥವಾ "},
    "en": {"which": "How many rupees?", "confirm": "{words}, that is {figure}. Shall I send it? Yes or no?", "choose": "{options}? Please say the full amount.",
           "paid": "Sent {figure}.", "stop": "Okay, nothing was sent.", "over": "{figure} is over the limit. Nothing was sent.",
           "unsure": "I am not sure whether the payment went through. Check before sending it again.", "or": " or "},
}


class State(str, Enum):
    ASKING = "asking"
    CONFIRMING = "confirming"
    PAID = "paid"
    STOPPED = "stopped"
    UNSURE = "unsure"
    """The payment service did not answer clearly. Never retried by itself."""


def figure(value: Decimal) -> str:
    """1250000.5 becomes ₹12,50,000.50"""
    whole, _, part = f"{value:.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    while head:
        head, tail = head[:-2], f"{head[-2:]},{tail}"
    return f"₹{tail}" + (f".{part}" if part != "00" else "")


@dataclass
class Guard:
    """One payment. Feed it what the caller says with :meth:`hear`, and say what it returns.

    ``pay`` gets the amount in paise and a key that stays the same for this payment. It should raise if it is not sure.
    """

    pay: Callable[[int, str], None]
    language: Language = "hi"
    limit: Decimal = Decimal(10_000)
    patience: int = 4
    """After this many turns without a clear answer, stop."""
    state: State = State.ASKING
    amount: Decimal | None = None
    key: str = field(default_factory=lambda: uuid.uuid4().hex)
    log: list[tuple[str, str]] = field(default_factory=list)
    _lost: int = 0
    _turns: int = 0

    @property
    def over(self) -> bool:
        return self.state in {State.PAID, State.STOPPED, State.UNSURE}

    def hear(self, said: str) -> str:
        if self.over:
            raise RuntimeError("this payment is finished. Make a new Guard for the next one")
        self._turns += 1
        reply = self._answer(said)
        if self._turns >= self.patience * 3 and not self.over:  # a different amount every time: something is wrong
            self.state, self.amount = State.STOPPED, None
            reply = _SAY[self.language]["stop"]
        self.log.append((said, reply))
        return reply

    def _answer(self, said: str) -> str:
        words = _SAY[self.language]
        found = amounts(said, bare=True)
        answer = _yes_or_no(said)
        if self.state is State.CONFIRMING:
            assert self.amount is not None
            same = all(a.clear and a.value == self.amount for a in found)
            if answer == "yes" and same:
                return self._pay(self.amount)
            if answer == "no" and not found:
                self.state, self.amount = State.STOPPED, None
                return words["stop"]
        elif answer == "no" and not found:
            self.state = State.STOPPED
            return words["stop"]
        if not found:
            return self._again(self._confirm(self.amount) if self.amount is not None else words["which"])
        if len(found) > 1 or not found[0].clear:
            self.state, self.amount = State.ASKING, None
            return self._again(self._options(found))
        value = found[0].value
        assert value is not None
        if value <= 0:
            return self._again(words["which"])
        if value > self.limit:
            self.state, self.amount = State.STOPPED, None
            return words["over"].format(figure=figure(value))
        if value != self.amount:
            self.amount = value
            self.state = State.CONFIRMING
            return self._confirm(value)
        return self._again(self._confirm(value))

    def _again(self, question: str) -> str:
        self._lost += 1
        if self._lost >= self.patience:
            self.state, self.amount = State.STOPPED, None
            return _SAY[self.language]["stop"]
        return question

    def _confirm(self, value: Decimal) -> str:
        whole = int(value)
        ways = {"hi": lambda: hindi(whole, "native"), "kn": lambda: kannada(whole, "native"), "en": lambda: english(whole)}[self.language]()
        said = ways[0] if whole == value and ways else figure(value)
        return _SAY[self.language]["confirm"].format(words=said, figure=figure(value))

    def _options(self, found: list[Amount]) -> str:
        values: list[Decimal] = []
        for a in found:
            values += [v for v in (a.value, a.low, a.high, *a.other) if v is not None and v not in values]
        if not values or any(a.unknown for a in found):
            return _SAY[self.language]["which"]
        words = _SAY[self.language]
        return words["choose"].format(options=words["or"].join(figure(v) for v in values[:3]))

    def _pay(self, value: Decimal) -> str:
        words = _SAY[self.language]
        self.state = State.UNSURE  # until we know better: if pay() breaks, this payment can never be sent twice
        try:
            self.pay(int(value * 100), self.key)
        except Exception as error:
            self.log.append(("[payment service]", type(error).__name__))
            return words["unsure"]
        self.state = State.PAID
        return words["paid"].format(figure=figure(value))


def _yes_or_no(said: str) -> Literal["yes", "no"] | None:
    """A no anywhere wins. A yes counts only when nothing surprising stands beside it."""
    words = re.findall(r"[a-z\u0900-\u0963\u0970-\u097f\u0c80-\u0ce5]+", clean(said).replace("'", ""))
    if any(w in _NO for w in words):
        return "no"
    if not any(w in _YES for w in words):
        return None
    rest = clean(said)
    for amount in amounts(said, bare=True):
        rest = rest.replace(amount.words, " ")
    left = re.findall(r"[a-z\u0900-\u0963\u0970-\u097f\u0c80-\u0ce5]+", rest.replace("'", ""))
    return "yes" if all(w in _YES or w in _FILLER for w in left) and "?" not in said else None
