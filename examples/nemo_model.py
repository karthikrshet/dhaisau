"""Let ``dhaisau run program`` use any NeMo speech model.

    dhaisau run program DATA runs/nemo --model stt_hi_conformer_ctc_medium \\
        --command "python examples/nemo_model.py stt_hi_conformer_ctc_medium"

NeMo writes to standard output while loading, so that is pointed elsewhere: only answers may appear there.
"""

import json
import os
import sys

answers = os.fdopen(os.dup(1), "w", encoding="utf-8", buffering=1)
os.dup2(2, 1)

from nemo.collections.asr.models import ASRModel  # noqa: E402

name = sys.argv[1]
model = ASRModel.restore_from(name) if name.endswith(".nemo") else ASRModel.from_pretrained(name)
model.eval()
for line in sys.stdin:
    result = model.transcribe([json.loads(line)["file"]], batch_size=1, verbose=False)
    first = result[0][0] if isinstance(result, tuple) else result[0]
    answers.write(json.dumps({"text": getattr(first, "text", first)}, ensure_ascii=False) + "\n")
