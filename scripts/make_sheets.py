"""Write the volunteers' sheets that the recording page reads. Run before publishing the site."""

import json
import sys
from pathlib import Path

from dhaisau.prompts import sheet

SHEETS = 60


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for language in ("hi", "kn"):
        for seed in range(1, SHEETS + 1):
            # The true amount stays out: the importer works it out again from the sheet number.
            rows = [{"id": p.id, "text": p.text} for p in sheet(language, 40, seed)]
            (out / f"{language}-{seed}.json").write_text(json.dumps(rows, ensure_ascii=False), "utf-8")
    print(f"{SHEETS * 2} sheets in {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "site/record/sheets"))
