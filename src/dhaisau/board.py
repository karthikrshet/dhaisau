"""Turn raw answers into a scoreboard, with honest margins and nothing published that should not be."""

from __future__ import annotations

import csv
import json
import math
import random
import shutil
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .collect import Clip, Store
from .providers import text_of
from .run import answers
from .score import Outcome, Result, score

DRAWS = 2000
FEWEST = 5
"""With fewer speakers than this, a margin of error would be make-believe, so none is given."""
PREVIEW = 20


@dataclass(frozen=True)
class Marked:
    clip: Clip
    transcript: str
    result: Result


def mark(store: Store, folder: Path, *, checked: bool = True, clips: Iterable[Clip] | None = None) -> tuple[list[Marked], int]:
    """Grade one run again from its raw answers. Also returns how many clips have no answer."""
    saved = answers(folder)
    out = []
    missing = 0
    for clip in store.select(checked=checked) if clips is None else clips:
        row = saved.get(clip.id)
        if row is None or row["sha256"] != clip.sha256:
            missing += 1
            continue
        words = text_of(row["raw"])
        out.append(Marked(clip, words, score(words, clip.rupees)))
    return out, missing


def _wilson(hits: int, total: int) -> tuple[float, float]:
    z = 1.96
    p, n = hits / total, total
    middle, wide = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (middle - wide) / (1 + z * z / n), (middle + wide) / (1 + z * z / n)


def _resample(groups: Sequence[tuple[float, int]], seed: str) -> tuple[float, float]:
    """95% interval of sum(a)/sum(b) when whole speakers are drawn again and again."""
    rng = random.Random(seed)
    rates = []
    for _ in range(DRAWS):
        drawn = rng.choices(groups, k=len(groups))
        rates.append(sum(a for a, _ in drawn) / sum(b for _, b in drawn))
    rates.sort()
    return rates[int(DRAWS * 0.025)], rates[int(DRAWS * 0.975) - 1]


def interval(marked: Iterable[Marked], outcome: Outcome, seed: str = "dhaisau") -> tuple[float, float] | None:
    """The wider of two intervals. Drawing speakers again covers people who differ, but gives no margin at all when
    every clip came out the same. Wilson's covers that."""
    by: defaultdict[str, list[int]] = defaultdict(list)
    for m in marked:
        by[m.clip.speaker].append(m.result.outcome is outcome)
    if len(by) < FEWEST:
        return None
    a = _resample([(sum(v), len(v)) for v in by.values()], seed)
    b = _wilson(sum(map(sum, by.values())), sum(map(len, by.values())))
    return max(0.0, min(a[0], b[0])), min(1.0, max(a[1], b[1]))


def _figures(marked: list[Marked]) -> dict[str, Any]:
    total = len(marked)
    out: dict[str, Any] = {"clips": total, "speakers": len({m.clip.speaker for m in marked})}
    for outcome in Outcome:
        out[outcome.value] = sum(m.result.outcome is outcome for m in marked)
    for outcome in (Outcome.RIGHT, Outcome.WRONG):
        span = interval(marked, outcome) if total else None
        out[f"{outcome.value}_range"] = [round(x, 4) for x in span] if span else None
    out["ten_times"] = sum(1 for m in marked if (t := m.result.times) is not None and (t >= 10 or t <= 1 / 10))
    return out


def compare(store: Store, before: Path, after: Path, *, checked: bool = True) -> dict[str, Any]:
    """Did ``after`` get more amounts right than ``before``, on the same clips, by more than the margin of error?"""
    old = {m.clip.id: m for m in mark(store, before, checked=checked)[0]}
    new = {m.clip.id: m for m in mark(store, after, checked=checked)[0]}
    by: defaultdict[str, list[int]] = defaultdict(list)
    for key in sorted(old.keys() & new.keys()):
        by[old[key].clip.speaker].append((new[key].result.outcome is Outcome.RIGHT) - (old[key].result.outcome is Outcome.RIGHT))
    if not by:
        raise ValueError("the two runs share no clips")
    clips = sum(map(len, by.values()))
    span = _resample([(sum(v), len(v)) for v in by.values()], "compare") if len(by) >= FEWEST else None
    verdict = "too few speakers to say" if span is None else "better" if span[0] > 0 else "worse" if span[1] < 0 else "no clear difference"
    return {"clips": clips, "speakers": len(by), "change": sum(map(sum, by.values())) / clips, "range": span, "verdict": verdict}


def _mistakes(folder: Path, marked: list[Marked]) -> int:
    """List wrong amounts for a person to confirm. Returns how many are not confirmed yet."""
    path = folder / "mistakes.csv"
    agreed: dict[tuple[str, str], str] = {}
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as file:
            agreed = {(r["clip"], r["heard"]): (r.get("agree") or "").strip().lower() for r in csv.DictReader(file)}
    rows = [m for m in marked if m.result.outcome is Outcome.WRONG]
    waiting = 0
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file)
        out.writerow(["clip", "expected", "heard", "transcript", "agree"])
        for m in rows:
            heard = str(m.result.heard)
            mine = agreed.get((m.clip.id, heard), "")
            waiting += mine != "yes"
            safe = f"'{m.transcript}" if m.transcript[:1] in "=+-@" and m.transcript else m.transcript  # not a formula
            out.writerow([m.clip.id, m.clip.rupees, heard, safe, mine])
    return waiting


def board(store: Store, runs: Iterable[Path], *, checked: bool = True, permissions: dict[str, str] | None = None,
          say: Callable[[str], None] = lambda _: None) -> tuple[dict[str, Any], list[str]]:
    """The scoreboard, and every reason why it may not be published yet."""
    blocks: list[str] = [*store.problems()]
    folders = list(runs)
    cards = {folder: json.loads((folder / "run.json").read_text("utf-8")) for folder in folders}
    if len({folder.name for folder in folders}) != len(folders):
        raise ValueError("two runs have the same folder name")
    # Everyone is graded on the same clips, so if one company may not hear a voice, that voice counts for nobody.
    clips = [c for c in store.select(checked=checked) if store.speakers[c.speaker].services or not any(c["hosted"] for c in cards.values())]
    if not clips:
        raise ValueError("no checked clips yet")
    synthetic = any(s.synthetic for s in store.speakers.values())
    if synthetic:
        blocks.append("these are computer voices, not people")
    if not checked:
        blocks.append("some clips were never listened to by a second person")
    models: list[dict[str, Any]] = []
    listed: list[dict[str, Any]] = []
    for folder, card in cards.items():
        marked, missing = mark(store, folder, clips=clips)
        name = folder.name
        if missing:
            blocks.append(f"{name}: {missing} clips have no answer")
        if card["hosted"] and not (permissions or {}).get(card["provider"]):
            blocks.append(f"{name}: no written permission from {card['provider']} on record")
        waiting = _mistakes(folder, marked)
        if waiting:
            blocks.append(f"{name}: {waiting} wrong amounts not confirmed by a person, see {folder / 'mistakes.csv'}")
        parts = [{"language": lang, "group": group, **_figures(some)} for lang in sorted({m.clip.language for m in marked})
                 for group in ("plain", "fraction", "close", "mixed")
                 if (some := [m for m in marked if m.clip.language == lang and m.clip.group == group])]
        models.append({"name": name, "model": card["model"], "hosted": card["hosted"], "missing": missing, **_figures(marked), "parts": parts})
        listed += [{"name": name, "clip": m.clip.id, "said": m.clip.text, "language": m.clip.language, "expected": m.clip.rupees,
                    "transcript": m.transcript, "heard": str(m.result.heard)}
                   for m in marked if m.result.outcome is Outcome.WRONG and store.speakers[m.clip.speaker].split == "public"]
        say(f"{name}: {len(marked)} graded")
    for one in models:
        one["ahead_of"] = [other["name"] for other in models if one["right_range"] and other["right_range"] and one["right_range"][0] > other["right_range"][1]]
    people = {c.speaker for c in clips}
    return {"synthetic": synthetic, "preview": len(people) < PREVIEW, "speakers": len(people), "clips": len(clips),
            "models": sorted(models, key=lambda m: m["name"]), "mistakes": listed}, blocks


def publish(store: Store, result: dict[str, Any], site: Path) -> None:
    """Write the board where the site reads it, with the recordings behind each listed mistake."""
    site.mkdir(parents=True, exist_ok=True)
    (site / "board.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")
    sounds = site / "audio"
    if sounds.exists():
        shutil.rmtree(sounds)  # so that a withdrawn voice does not stay behind
    sounds.mkdir()
    for row in result["mistakes"]:
        shutil.copyfile(store.path(store.clips[row["clip"]]), sounds / f"{row['clip']}.wav")
