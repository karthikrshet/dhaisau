import http.server
import itertools
import json
import threading
from collections.abc import Iterator
from decimal import Decimal

import pytest

from dhaisau.guard import Guard, State, figure
from dhaisau.sandpay import SandPay
from dhaisau.speak import hindi, kannada


class Till:
    def __init__(self, error: Exception | None = None) -> None:
        self.paid: list[tuple[int, str]] = []
        self.error = error

    def __call__(self, paise: int, key: str) -> None:
        self.paid.append((paise, key))
        if self.error:
            raise self.error


def talk(*said: str, till: Till | None = None, **options: object) -> tuple[Guard, Till]:
    till = till or Till()
    guard = Guard(till, **options)  # type: ignore[arg-type]
    for words in said:
        if not guard.over:
            guard.hear(words)
    return guard, till


def test_pays_after_a_plain_yes() -> None:
    till = Till()
    guard = Guard(till)
    assert "₹250" in guard.hear("dhai sau rupaye bhej do")
    assert till.paid == []
    assert guard.hear("haan ji") == "₹250 भेज दिए।"
    assert till.paid == [(25_000, guard.key)]
    with pytest.raises(RuntimeError):
        guard.hear("haan")
    assert len(till.paid) == 1


@pytest.mark.parametrize(("language", "first", "yes"), [
    ("hi", "ढाई सौ रुपये", "हां भेज दो"), ("hi", "250", "theek hai"), ("kn", "ಇನ್ನೂರ ಐವತ್ತು ರೂಪಾಯಿ ಕಳಿಸು", "ಹೌದು ಕಳಿಸಿ"), ("kn", "₹250", "houdu"),
    ("en", "two hundred and fifty rupees", "Yes, please."), ("hi", "dhai sau", "haan dhai sau"), ("en", "₹250", "yes 250 rupees"),
])
def test_yes_in_three_languages(language: str, first: str, yes: str) -> None:
    guard, till = talk(first, yes, language=language)
    assert [p for p, _ in till.paid] == [25_000], guard.log


@pytest.mark.parametrize("reply", ["", "hmm", "nahi", "haan nahi", "yes no wait", "haan?", "haan paanch sau", "haan do sau", "hello", "yes but later", "haan 2500", "ok tomorrow",
                                   "yes to the other one", "bhej do", "₹250", "dhai sau", "do dhai sau haan", "ಬೇಡ", "ಹೌದು ಅಲ್ಲ", "don't", "haan aur sau"])
def test_anything_else_does_not_pay(reply: str) -> None:
    _, till = talk("dhai sau rupaye", reply)
    assert till.paid == []


def test_a_correction_must_be_confirmed_again() -> None:
    guard, till = talk("dhai hazaar rupaye", "nahi, dhai sau")
    assert (guard.state, guard.amount, till.paid) == (State.CONFIRMING, Decimal(250), [])
    guard.hear("haan")
    assert till.paid == [(25_000, guard.key)]


@pytest.mark.parametrize("unclear", ["do dhai sau", "bhej do sau", "two fifty", "sau aur phir paanch sau rupaye", "ek sau pachblah rupaye"])
def test_unclear_amounts_cannot_be_confirmed(unclear: str) -> None:
    guard, till = talk(unclear, "haan")
    assert till.paid == []
    assert guard.amount is None
    assert "do" not in guard.log[0][1]


def test_limits() -> None:
    guard, till = talk("ek lakh rupaye", "haan")
    assert (guard.state, till.paid) == (State.STOPPED, [])
    guard, till = talk("dus hazaar rupaye", "haan")
    assert guard.state is State.PAID
    assert talk("zero rupees", "haan")[1].paid == []
    assert talk("shunya rupaye", "yes")[1].paid == []


def test_gives_up_instead_of_going_round_forever() -> None:
    guard, _ = talk(*["hmm"] * 10)
    assert (guard.state, len(guard.log)) == (State.STOPPED, 4)
    guard, till = talk(*(f"₹{n}" for n in range(100, 200)))
    assert (guard.state, len(guard.log), till.paid) == (State.STOPPED, 12, [])


def test_an_unsure_payment_is_never_sent_twice() -> None:
    guard, till = talk("sau rupaye", "haan", "haan", "haan", till=Till(TimeoutError()))
    assert guard.state is State.UNSURE
    assert len(till.paid) == 1
    assert guard.log[-1][1].startswith("भुगतान")


def test_no_order_of_words_pays_an_amount_that_was_not_just_read_back() -> None:
    """Every conversation of up to four turns, from a set of awkward things to say."""
    things = ["dhai sau", "dhai hazaar", "haan", "nahi", "hmm", "do dhai sau", "haan paanch sau", "bhej do sau"]
    count = 0
    for turns in range(1, 5):
        for said in itertools.product(things, repeat=turns):
            till = Till()
            guard = Guard(till)
            for words in said:
                if guard.over:
                    break
                before = guard.log[-1][1] if guard.log else ""
                already = len(till.paid)
                guard.hear(words)
                if len(till.paid) > already:
                    count += 1
                    assert words in {"haan", "haan paanch sau"}
                    assert figure(Decimal(till.paid[-1][0]) / 100) in before
            assert len(till.paid) <= 1
    assert count > 50


@pytest.mark.parametrize(("rupees", "speak", "language"), [(n, s, lang) for n in (1, 75, 250, 1500, 1750, 9999) for s, lang in ((hindi, "hi"), (kannada, "kn"))])
def test_what_it_reads_back_is_what_it_pays(rupees: int, speak: object, language: str) -> None:
    guard, till = talk(f"₹{rupees}", "yes", language=language)
    assert speak(rupees, "native")[0] in guard.log[0][1]  # type: ignore[operator]
    assert till.paid[0][0] == rupees * 100


@pytest.fixture
def shop() -> Iterator[tuple[str, list[dict[str, object]]]]:
    seen: list[dict[str, object]] = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append({**order, "path": self.path, "login": self.headers["Authorization"]})
            body = json.dumps({**order, "id": "order_1"}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: object) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", seen
    server.shutdown()
    server.server_close()


def test_sandpay(shop: tuple[str, list[dict[str, object]]]) -> None:
    address, seen = shop
    pay = SandPay(address)
    guard = Guard(pay)
    guard.hear("dhai sau rupaye")
    guard.hear("haan")
    assert guard.state is State.PAID
    assert (seen[0]["amount"], seen[0]["currency"], seen[0]["receipt"], seen[0]["path"]) == (25_000, "INR", guard.key, "/v1/orders")


@pytest.mark.parametrize("address", ["https://api.razorpay.com", "http://10.0.0.1:4010", "http://localhost.evil.com", "http://localhost@evil.com", "ftp://localhost", "http://a@localhost"])
def test_sandpay_must_be_on_this_machine(address: str) -> None:
    with pytest.raises(ValueError, match="this machine"):
        SandPay(address)


def test_live_keys_are_refused() -> None:
    with pytest.raises(ValueError, match="test keys"):
        SandPay(key="rzp_live_abc")
