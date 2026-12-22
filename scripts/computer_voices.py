"""Make zip files like a volunteer's, spoken by a computer voice. For testing the software only.

These say nothing about how any model hears people, and dhaisau refuses to publish a score made from them.
Needs espeak-ng and ffmpeg.
"""

import argparse
import json
import random
import subprocess
import tempfile
import zipfile
from pathlib import Path

from dhaisau.collect import CONSENT
from dhaisau.prompts import sheet

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--voices", type=int, default=6)
    parser.add_argument("--size", type=int, default=12)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(7)
    for n in range(args.voices):
        language = ("hi", "kn")[n % 2]
        code = "".join(rng.choices(LETTERS, k=8))
        prompts = sheet(language, args.size, n + 1)
        voice = [f"-v{language}+{rng.choice(['m1', 'm3', 'm7', 'f2', 'f4'])}", f"-p{rng.randrange(35, 65)}", f"-s{rng.randrange(130, 165)}"]
        session = {
            "format": 1, "synthetic": True, "sheet": {"language": language, "seed": n + 1, "size": args.size},
            "speaker": {"code": code, "language": language, "region": "Other", "age": "18-25", "place": "quiet"},
            "consent": {"form": CONSENT, "shown": "en", "adult": True, "record": True, "publish": True, "services": True, "train": True, "date": "2026-12-23"},
            "clips": [{"prompt": p.id, "file": f"{i:03}.wav"} for i, p in enumerate(prompts, 1)],
        }
        with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(args.out / f"dhaisau-{code}.zip", "w") as pack:
            pack.writestr("session.json", json.dumps(session))
            for i, prompt in enumerate(prompts, 1):
                raw, good = Path(folder, "raw.wav"), Path(folder, f"{i:03}.wav")
                subprocess.run(["espeak-ng", *voice, "-w", raw, prompt.text], check=True)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", good], check=True)
                pack.write(good, good.name)
    print(f"{args.voices} packs in {args.out}")


if __name__ == "__main__":
    main()
