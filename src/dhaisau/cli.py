"""``dhaisau "dhai sau bhej do"`` and friends."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import zipfile
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import __version__
from .board import board, compare, publish
from .collect import Store
from .guard import Guard, figure
from .parse import Amount, amounts
from .prompts import sheet
from .providers import ElevenLabs, Program, Provider, Sarvam, Whisper
from .review import read_decisions, review_page
from .run import run as play
from .sandpay import SandPay
from .score import Outcome, score, summarise
from .speak import english, hindi, kannada
from .train import manifests


def describe(found: Amount) -> str:
    if found.value is None:
        assert found.low is not None
        assert found.high is not None
        return f"{figure(found.low)} to {figure(found.high)}  (a range: ask)"
    note = ""
    if found.other:
        note = f"  (or {', '.join(figure(v) for v in found.other)}: ask)"
    elif found.unknown:
        note = f"  (but I do not know the word {found.unknown}: ask)"
    elif found.informal:
        note = "  (shorthand: ask)"
    return figure(found.value) + note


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

    data = commands.add_parser("data", help="look after the volunteers' recordings").add_subparsers(dest="action", required=True)
    for name, text, extra in (
        ("add", "add volunteers' zip files", ("packs",)),
        ("status", "count speakers and clips, and check that everything adds up", ()),
        ("review", "make a page for listening to new clips", ()),
        ("decide", "apply what the listener decided", ("decisions",)),
        ("withdraw", "delete everything from one volunteer", ("code",)),
        ("train", "write training files for NVIDIA NeMo", ("out",)),
    ):
        one = data.add_parser(name, help=text)
        one.add_argument("data", type=Path, help="the data folder")
        for field in extra:
            one.add_argument(field, **({"nargs": "+", "type": Path} if field == "packs" else {} if field == "code" else {"type": Path}))
    runner = commands.add_parser("run", help="play the clips to a model and keep its answers")
    runner.add_argument("provider", choices=["sarvam", "elevenlabs", "whisper", "program"])
    runner.add_argument("data", type=Path)
    runner.add_argument("out", type=Path, help="folder for this model's answers")
    runner.add_argument("--model", help="model name, a Whisper folder, or a label for your program")
    runner.add_argument("--mode", help="Sarvam only: transcribe, verbatim, translit or codemix")
    runner.add_argument("--command", dest="program", help="for 'program': what to start")
    runner.add_argument("--price", type=Decimal, help="rupees per hour of audio, from the company's price page")
    runner.add_argument("--limit", type=Decimal, help="stop before spending more rupees than this")
    runner.add_argument("--unchecked", action="store_true", help="also use clips that nobody has listened to")
    show = commands.add_parser("board", help="grade runs and make the scoreboard")
    show.add_argument("data", type=Path)
    show.add_argument("runs", type=Path, nargs="+")
    show.add_argument("--publish", type=Path, metavar="SITE", help="write it to the public site, if nothing stands in the way")
    show.add_argument("--unchecked", action="store_true")
    versus = commands.add_parser("compare", help="is the second run better than the first, beyond the margin of error?")
    versus.add_argument("data", type=Path)
    versus.add_argument("before", type=Path)
    versus.add_argument("after", type=Path)
    versus.add_argument("--unchecked", action="store_true")
    talk = commands.add_parser("guard", help="try the payment guard by typing. No real money, ever")
    talk.add_argument("--language", choices=["hi", "kn", "en"], default="hi")
    talk.add_argument("--limit", type=Decimal, default=Decimal(10_000))
    talk.add_argument("--sandpay", metavar="ADDRESS", help="send confirmed payments to SandPay on this machine")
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
    if args.command == "data":
        return _data(args)
    if args.command == "run":
        return _run(args)
    if args.command == "board":
        return _board(args)
    if args.command == "compare":
        result = compare(Store(args.data), args.before, args.after, checked=not args.unchecked)
        span = result["range"]
        margin = f" (95% range {span[0]:+.1%} to {span[1]:+.1%})" if span else ""
        print(f"{result['verdict']}: {result['change']:+.1%} right{margin}, {result['clips']} clips, {result['speakers']} speakers")
        return 0
    if args.command == "guard":
        return _guard(args)
    return _grade(args.file)


def _data(args: argparse.Namespace) -> int:
    store = Store(args.data)
    if args.action == "add":
        worst = 0
        for pack in args.packs:
            try:
                speaker, kept, refused = store.add(pack)
            except (ValueError, OSError, zipfile.BadZipFile) as error:
                print(f"{pack.name}: refused. {error}")
                worst = 1
                continue
            print(f"{pack.name}: {speaker.code}, {len(kept)} clips added")
            for line in refused:
                print(f"  left out {line}")
        return worst
    if args.action == "status":
        for split in ("public", "private", "train"):
            clips = store.select(splits=[split], checked=False)
            print(f"{split:8} {len({c.speaker for c in clips}):4} speakers  {len(clips):5} clips  {sum(1 for c in clips if c.checked_by):5} checked")
        problems = store.problems()
        print("\n".join(problems) or "Everything adds up.")
        return 1 if problems else 0
    if args.action == "review":
        page, waiting = review_page(store)
        print(f"{waiting} clips to hear. Open {page}")
        return 0
    if args.action == "decide":
        good, bad = store.decide(*read_decisions(args.decisions))
        print(f"{good} accepted, {bad} deleted")
        return 0
    if args.action == "withdraw":
        print(f"{store.withdraw(args.code)} clips deleted. {args.code} will be refused from now on. Run board --publish again to clear the site.")
        return 0
    made = manifests(store, args.out)
    print(f"{made.train} clips to train on and {made.check} to check with, from {made.speakers} speakers who are not in the test")
    return 0


def _run(args: argparse.Namespace) -> int:
    store = Store(args.data)
    provider: Provider
    if args.provider == "sarvam":
        provider = Sarvam(args.model, args.mode)
    elif args.provider == "elevenlabs":
        provider = ElevenLabs(args.model)
    elif args.provider == "whisper":
        if not args.model:
            raise ValueError("--model must be the folder of a Whisper model, see docs/RUNNING.md")
        provider = Whisper(Path(args.model))
    else:
        if not args.program or not args.model:
            raise ValueError("a program needs --command and a --model name")
        provider = Program(args.program, args.model)
    if provider.hosted:
        print(f"Read {provider.name}'s terms first: some forbid tests like this without written permission. See docs/TERMS.md.", file=sys.stderr)
    try:
        report = play(store, provider, args.out, checked=not args.unchecked, limit=args.limit, price=args.price, say=lambda s: print(s, file=sys.stderr))
    finally:
        provider.close()
    print(f"{report.done} new answers, {report.already} from before, {len(report.failed)} failed, about ₹{report.spent:.2f} spent")
    if report.withheld:
        print(f"{report.withheld} clips stayed here, because those people did not agree to companies")
    for line in report.failed:
        print(f"  {line}")
    if report.stopped:
        print(f"Stopped: {report.stopped}. Run the same command again to go on.")
    return 1 if report.stopped or report.failed else 0


def _board(args: argparse.Namespace) -> int:
    store = Store(args.data)
    paper = args.data / "permissions.json"
    allowed = json.loads(paper.read_text("utf-8")) if paper.exists() else {}
    result, blocks = board(store, args.runs, checked=not args.unchecked, permissions=allowed)
    for model in result["models"]:
        print(f"{model['name']}: " + "  ".join(f"{o.value} {model[o.value]}" for o in Outcome) + f"  of {model['clips']}, {model['speakers']} speakers")
        if model["right_range"]:
            print(f"  right between {model['right_range'][0]:.0%} and {model['right_range'][1]:.0%}")
    if blocks:
        print("Not ready to publish:")
        for line in blocks:
            print(f"  {line}")
    if args.publish:
        if blocks:
            return 1
        publish(store, result, args.publish)
        print(f"Written to {args.publish}")
    return 0


def _guard(args: argparse.Namespace) -> int:
    shop = SandPay(args.sandpay) if args.sandpay else None
    guard = Guard(shop or (lambda paise, key: None), language=args.language, limit=args.limit)
    print("Say an amount, for example: dhai sau rupaye bhej do")
    while not guard.over:
        try:
            said = input("you    ")
        except EOFError:
            print()
            break
        print(f"guard  {guard.hear(said)}")
    for order in shop.orders if shop else []:
        print(f"SandPay made order {order['id']} for {figure(Decimal(order['amount']) / 100)}")
    return 0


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
                heard = f", heard {figure(result.heard)}" if result.heard is not None else ""
                print(f"line {number}: {result.outcome.value}, expected {figure(result.expected)}{heard}: {row['transcript']}")
    summary = summarise(results)
    print("  ".join(f"{o.value} {summary.counts[o]} ({summary.share(o):.0%})" for o in Outcome) + f"  of {summary.total}")
    return 0


def run() -> None:
    try:
        sys.exit(main())
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        print(f"dhaisau: {error}", file=sys.stderr)
        sys.exit(2)
