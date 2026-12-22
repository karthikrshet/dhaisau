# Running models

Every run keeps the raw answers in its own folder. If it stops, start the same command again and it goes on from there. Clips that were already answered are never paid for twice.

## Open models

```bash
pip install 'dhaisau[whisper]'
curl -L https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.tar.bz2 | tar xj
dhaisau run whisper voices/ runs/whisper-small --model sherpa-onnx-whisper-small
```

On two processor cores the small model needs about 15 seconds per clip.

Anything else can be a model if a small program wraps it: it reads `{"file": "...", "language": "hi"}` and writes `{"text": "..."}`, one JSON object per line. There are examples for [NVIDIA NeMo](../examples/nemo_model.py) and [AI4Bharat's IndicConformer](../examples/indicconformer.py). The first has been run. The second has not, because its model needs a Hugging Face login.

```bash
dhaisau run program voices/ runs/nemo-hi --model stt_hi_conformer_ctc_medium \
  --command "python examples/nemo_model.py stt_hi_conformer_ctc_medium"
```

## Companies

**Read [TERMS.md](TERMS.md) first.** Then look up the price per hour of audio on the company's price page.

```bash
export SARVAM_API_KEY=...
dhaisau run sarvam voices/ runs/sarvam --price 30 --limit 200       # rupees: an example price, not the real one

export ELEVENLABS_API_KEY=...
dhaisau run elevenlabs voices/ runs/elevenlabs --price 30 --limit 200
```

- The run stops before it would pass `--limit`. Failed clips count as spent, because they may be billed.
- Only voices whose owners agreed to companies are sent. The scoreboard then uses those same voices for every model.
- The adapters follow the companies' documentation of December 2026 and are tested against copies of it. **They have not yet been run with a real key.**

## Grading

```bash
dhaisau board voices/ runs/whisper-small runs/sarvam
dhaisau compare voices/ runs/before runs/after
```

`board` writes `mistakes.csv` into each run. Listen to each clip, and write `yes` in the column `agree` if the model really wrote a different amount. If it did not, our parser is at fault: open an issue, and do not publish.
