"""Let ``dhaisau run program`` use AI4Bharat's IndicConformer.

    pip install transformers torch torchaudio onnxruntime
    dhaisau run program DATA runs/indicconformer --model indic-conformer-600m \\
        --command "python examples/indicconformer.py REVISION"

The model is gated: accept its terms on Hugging Face and log in first. It also runs code from its own repository
on your computer, so read that code, then give the commit you read as REVISION.
"""

import json
import os
import sys

answers = os.fdopen(os.dup(1), "w", encoding="utf-8", buffering=1)
os.dup2(2, 1)

import torchaudio  # noqa: E402
from transformers import AutoModel  # noqa: E402

model = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual", revision=sys.argv[1], trust_remote_code=True)
for line in sys.stdin:
    asked = json.loads(line)
    sound, _ = torchaudio.load(asked["file"])
    answers.write(json.dumps({"text": model(sound, asked["language"], "ctc")}, ensure_ascii=False) + "\n")
