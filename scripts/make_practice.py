"""Make ``site/practice.json`` from runs over computer voices. Model names are left out: this is not a result."""

import json
import sys
from pathlib import Path

from dhaisau.board import board
from dhaisau.collect import Store

data, *runs = map(Path, sys.argv[1:])
result, _ = board(Store(data), runs)
if not result["synthetic"]:
    raise SystemExit("this is only for computer voices")
names = {m["name"]: f"Model {'ABCDEFGH'[n]}" for n, m in enumerate(result["models"])}
for model in result["models"]:
    model.update(name=names[model["name"]], model="", ahead_of=[])
result["mistakes"] = []
Path("site/practice.json").write_text(json.dumps(result, indent=1) + "\n", "utf-8")
print(f"{len(runs)} models, {result['clips']} clips")
