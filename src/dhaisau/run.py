"""Play every clip to one model and keep its raw answers. Stops at the spending limit and picks up where it left off."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from .collect import Clip, Store
from .providers import Provider, ServiceError


@dataclass(frozen=True)
class Report:
    done: int
    already: int
    failed: tuple[str, ...]
    withheld: int
    """Clips whose speaker did not agree to be sent to a company."""
    spent: Decimal
    stopped: str | None = None


def answers(folder: Path) -> dict[str, dict[str, Any]]:
    """Saved answers by clip. A half-written last line, from a crash, is ignored and asked again."""
    path = folder / "answers.jsonl"
    out: dict[str, dict[str, Any]] = {}
    for line in path.read_text("utf-8").splitlines() if path.exists() else []:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        out[row["clip"]] = row
    return out


def run(store: Store, provider: Provider, folder: Path, *, checked: bool = True, limit: Decimal | None = None, price: Decimal | None = None,
        say: Callable[[str], None] = lambda _: None) -> Report:
    """``price`` is in rupees per hour of audio. Hosted services must have both a price and a limit."""
    if provider.hosted and (limit is None or price is None):
        raise ValueError("a paid service needs a price per hour of audio and a spending limit")
    card = {"provider": provider.name, "model": provider.model, "hosted": provider.hosted, "settings": dict(provider.settings)}
    folder.mkdir(parents=True, exist_ok=True)
    about = folder / "run.json"
    if about.exists():
        if json.loads(about.read_text("utf-8")) != card:
            raise ValueError(f"{folder} holds answers from another model or other settings. Use a new folder")
    else:
        about.write_text(json.dumps(card, ensure_ascii=False, indent=1), "utf-8")

    clips = sorted(store.select(checked=checked), key=lambda c: c.id)
    allowed = [c for c in clips if not provider.hosted or store.speakers[c.speaker].services]
    old = answers(folder)
    waiting = [c for c in allowed if old.get(c.id, {}).get("sha256") != c.sha256]
    spent = sum((Decimal(row["cost"]) for row in old.values()), Decimal(0))
    failed: list[str] = []
    done = in_a_row = 0
    stopped = None
    path = folder / "answers.jsonl"
    if path.exists() and not path.read_bytes().endswith(b"\n") and path.stat().st_size:
        with path.open("a", encoding="utf-8") as file:
            file.write("\n")  # so that the next answer does not join a broken line
    with path.open("a", encoding="utf-8") as file:
        for clip in waiting:
            cost = _cost(clip, price)
            if limit is not None and spent + cost > limit:
                stopped = f"the next clip would pass the limit of ₹{limit}"
                break
            try:
                raw = provider.hear(store.path(clip), clip.language)
            except ServiceError as error:
                spent += cost  # it may still be billed, so count it
                failed.append(f"{clip.id}: {error}")
                in_a_row += 1
                if error.fatal or in_a_row == 3:
                    stopped = str(error) if error.fatal else "three clips in a row failed"
                    break
                continue
            in_a_row = 0
            spent += cost
            done += 1
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            file.write(json.dumps({"clip": clip.id, "sha256": clip.sha256, "at": now, "cost": str(cost), "raw": raw}, ensure_ascii=False) + "\n")
            file.flush()
            say(f"{done + len(allowed) - len(waiting)}/{len(allowed)}  {clip.id}")
    return Report(done, len(allowed) - len(waiting), tuple(failed), len(clips) - len(allowed), spent, stopped)


def _cost(clip: Clip, price: Decimal | None) -> Decimal:
    return (Decimal(str(clip.seconds)) * price / 3600).quantize(Decimal("0.0001")) if price else Decimal(0)
