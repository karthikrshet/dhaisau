# Making a better open model

The question: can an open model learn Indian amounts of money from a few hours of speech?

```bash
dhaisau data train voices/ out/
python training/finetune.py --base stt_hi_conformer_ctc_medium --language hi \
  --train out/train.json --check out/check.json --save money-hi.nemo
```

You need `nemo_toolkit[asr]` with a PyTorch version that it supports (3.0.0 worked with 2.9.1, but not with 2.16), and a GPU.

Then test the model from before and the one from after, on people whom neither has heard:

```bash
dhaisau run program voices/ runs/before --model before --command "python examples/nemo_model.py stt_hi_conformer_ctc_medium"
dhaisau run program voices/ runs/after --model after --command "python examples/nemo_model.py money-hi.nemo"
dhaisau compare voices/ runs/before runs/after
```

If the answer is "no clear difference", that is the result, and it gets published too.

- `data train` uses only people who agreed to training. None of them is in the test set, and none is in both files.
- By default only the last layer changes, because a small set of money sentences can make a model forget everything else. Also test it on ordinary speech before you use it anywhere.
- Never add a company's transcripts to the training files. See [TERMS.md](../docs/TERMS.md).

**What has been tried:** the whole path, with a tiny model and computer voices, on a processor. No useful model has been trained yet.
