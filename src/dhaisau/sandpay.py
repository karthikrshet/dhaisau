"""Pay into SandPay (https://github.com/karthikrshet/SandPay), which behaves like a payment gateway and moves no money.

This refuses every address that is not your own machine, so the demo cannot reach a real gateway by accident.
"""

from __future__ import annotations

import base64
import json
import urllib.parse
import urllib.request
from typing import Any

_LOCAL = {"127.0.0.1", "localhost", "::1"}


class SandPay:
    def __init__(self, address: str = "http://127.0.0.1:4010", key: str = "rzp_test_SandPayDemo001", secret: str = "sandpay_demo_secret") -> None:
        parts = urllib.parse.urlsplit(address)
        if parts.scheme != "http" or parts.hostname not in _LOCAL or parts.username:
            raise ValueError("SandPay must run on this machine, for example http://127.0.0.1:4010")
        if not key.startswith("rzp_test_"):
            raise ValueError("only test keys are accepted here")
        self.address = address.rstrip("/")
        self._login = base64.b64encode(f"{key}:{secret}".encode()).decode()
        self.orders: list[dict[str, Any]] = []

    def __call__(self, paise: int, key: str) -> None:
        body = json.dumps({"amount": paise, "currency": "INR", "receipt": key[:40]}).encode()
        request = urllib.request.Request(f"{self.address}/v1/orders", body, {"Content-Type": "application/json", "Authorization": f"Basic {self._login}"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=10) as reply:
            order = json.loads(reply.read(1_000_000))
        if order.get("amount") != paise or not order.get("id"):
            raise RuntimeError("SandPay answered with a different amount")
        self.orders.append(order)
