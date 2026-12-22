"""Fine-tune a NeMo CTC speech model on the files from ``dhaisau data train``.

    python training/finetune.py --base stt_hi_conformer_ctc_medium --train out/train.json --check out/check.json --save money-hi.nemo

``--base`` is a .nemo file or the name of a pretrained NeMo model. Needs ``nemo_toolkit[asr]``, and a GPU to be useful.
The model keeps its own alphabet, so a Hindi model must be given Hindi clips: use ``--language``.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path


def usable(source: Path, language: str, letters: set[str] | None, out: Path) -> int:
    """Keep one language, and drop lines with letters the model cannot write. Returns how many are left."""
    rows = [json.loads(line) for line in source.read_text("utf-8").splitlines() if line.strip()]
    kept = [r for r in rows if r["lang"] == language and (letters is None or set(r["text"]) <= letters)]
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), "utf-8")
    print(f"{source.name}: {len(kept)} of {len(rows)} clips used")
    return len(kept)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", required=True)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--check", type=Path, required=True)
    parser.add_argument("--save", type=Path, required=True)
    parser.add_argument("--language", choices=["hi", "kn"], default="hi")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--rate", type=float, default=1e-5, help="learning rate. Small, so that it does not forget everything else")
    parser.add_argument("--train-encoder", action="store_true", help="also change the listening part. Only with hours of audio")
    args = parser.parse_args()

    import lightning.pytorch as pl
    import torch
    from nemo.collections.asr.models import ASRModel
    from omegaconf import OmegaConf, open_dict

    pl.seed_everything(1)
    model = ASRModel.restore_from(args.base) if args.base.endswith(".nemo") else ASRModel.from_pretrained(args.base)
    if not hasattr(model, "decoder") or not hasattr(model.decoder, "vocabulary"):
        raise SystemExit("this script needs a CTC model")
    letters = set("".join(model.decoder.vocabulary).replace("▁", "")) | {" "}

    with tempfile.TemporaryDirectory() as folder:
        train, check = Path(folder, "train.json"), Path(folder, "check.json")
        if not usable(args.train, args.language, letters, train) or not usable(args.check, args.language, letters, check):
            raise SystemExit("nothing left to train on or to check with")
        shared = {"sample_rate": 16000, "num_workers": 2, "pin_memory": torch.cuda.is_available(), "max_duration": 20.0, "trim_silence": False}
        if "labels" in model.cfg:
            shared["labels"] = list(model.cfg.labels)
        with open_dict(model.cfg):
            model.cfg.train_ds = OmegaConf.create({**shared, "manifest_filepath": str(train), "batch_size": args.batch, "shuffle": True})
            model.cfg.validation_ds = OmegaConf.create({**shared, "manifest_filepath": str(check), "batch_size": args.batch, "shuffle": False})
        model.setup_training_data(model.cfg.train_ds)
        model.setup_validation_data(model.cfg.validation_ds)
        if not args.train_encoder:
            model.encoder.freeze()
        best = pl.callbacks.ModelCheckpoint(dirpath=folder, monitor="val_wer", mode="min", save_top_k=1)
        trainer = pl.Trainer(max_epochs=args.epochs, accelerator="auto", devices=1, logger=False, callbacks=[best], log_every_n_steps=1,
                             gradient_clip_val=1.0, num_sanity_val_steps=0)
        with open_dict(model.cfg):
            model.cfg.optim = OmegaConf.create({"name": "adamw", "lr": args.rate, "weight_decay": 1e-3})
        model.set_trainer(trainer)
        model.setup_optimization(model.cfg.optim)
        trainer.fit(model)
        if best.best_model_path:
            model.load_state_dict(torch.load(best.best_model_path, map_location="cpu", weights_only=False)["state_dict"])
            print(f"best check error rate: {float(best.best_model_score):.3f}")
    model.save_to(str(args.save))
    print(f"Saved {args.save}. Now test it on people it has never heard: see training/README.md")


if __name__ == "__main__":
    main()
