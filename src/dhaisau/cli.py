"""``dhaisau "dhai sau bhej do"`` and friends."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import __version__
from .parse import Amount, amounts
from .prompts import sheet
from .score import Outcome, score, summarise
from .speak import english, hindi, kannada


def rupees(value: Decimal) -> str:
    """1250000.5 becomes ₹12,50,000.50"""
    whole, _, part = f"{value:.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    while head:
        head, tail = head[:-2], f"{head[-2:]},{tail}"
    return f"₹{tail}" + (f".{part}" if part != "00" else "")


def describe(found: Amount) -> str:
    if found.value is None:
        assert found.low is not None
        assert found.high is not None
        return f"{rupees(found.low)} to {rupees(found.high)}  (a range: ask)"
    note = ""
    if found.other:
        note = f"  (or {', '.join(rupees(v) for v in found.other)}: ask)"
    elif found.unknown:
        note = f"  (but I do not know the word {found.unknown}: ask)"
    elif found.informal:
        note = "  (shorthand: ask)"
    return rupees(found.value) + note


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dhaisau", description="Spoken amounts of money in Hindi, Kannada and English.")
    parser.add_argument("--version", action="version", version=f"dhaisau {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    hear = commands.add_parser("hear", help="find the amounts in some text")
    hear.add_argument("text", nargs="+")
    say = commands.add_parser("say", help="show how an amount is said")
    say.add_argument("rupees", type=int)
    grade = commands.add_parser("score", help="grade a CSV file with the columns transcript and rupees")
    grade.add_argument("file", type=Path)
    prompts = commands.add_parser("prompts", help="print a sheet for one volunteer, as JSON lines")
    prompts.add_argument("language", choices=["hi", "kn"])
    prompts.add_argument("--size", type=int, default=40)
    prompts.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)

    if args.command == "hear":
        found = amounts(" ".join(args.text), bare=True)
        for amount in found:
            print(f"{amount.words}  =  {describe(amount)}")
        if not found:
            print("No amount found.")
        return 0 if found else 1
    if args.command == "say":
        for name, ways in (("Hindi", [*hindi(args.rupees, "native"), *hindi(args.rupees)]),
                           ("Kannada", [*kannada(args.rupees, "native"), *kannada(args.rupees)]), ("English", english(args.rupees))):
            print(f"{name}: {' / '.join(ways)}")
        return 0
    if args.command == "prompts":
        for prompt in sheet(args.language, args.size, args.seed):
            print(json.dumps(prompt.__dict__, ensure_ascii=False))
        return 0
    return _grade(args.file)


def _grade(file: Path) -> int:
    with file.open(encoding="utf-8-sig", newline="") as handle:
        rows = csv.DictReader(handle)
        if not {"transcript", "rupees"} <= set(rows.fieldnames or []):
            raise ValueError(f"{file} needs the columns transcript and rupees")
        results = []
        for number, row in enumerate(rows, 2):
            try:
                results.append(score(row["transcript"] or "", Decimal(row["rupees"] or "")))
            except InvalidOperation:
                raise ValueError(f"{file}, line {number}: rupees is not a number") from None
            result = results[-1]
            if result.outcome is not Outcome.RIGHT:
                heard = f", heard {rupees(result.heard)}" if result.heard is not None else ""
                print(f"line {number}: {result.outcome.value}, expected {rupees(result.expected)}{heard}: {row['transcript']}")
    summary = summarise(results)
    print("  ".join(f"{o.value} {summary.counts[o]} ({summary.share(o):.0%})" for o in Outcome) + f"  of {summary.total}")
    return 0


def run() -> None:
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print(f"dhaisau: {error}", file=sys.stderr)
        sys.exit(2)
