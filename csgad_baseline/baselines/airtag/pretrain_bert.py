"""AIRTAG Stage 1: BERT MLM pretraining on the serialized CloudTrail corpus.

Per spec/03_airtag_spec.md §2.1 / §4.2 / §5.1:
  - base_model = bert-base-uncased
  - mlm_probability = 0.15
  - num_train_epochs = 3
  - per_device_train_batch_size = 32 (4 GPUs → 128 effective)
  - learning_rate = 5e-5
  - max_seq_length = 256
  - fp16 for throughput

Launch (4-GPU DDP):
  torchrun --nproc_per_node=4 csgad_baseline/baselines/airtag/pretrain_bert.py \\
    --corpus_path artifacts/airtag/train_text.txt \\
    --output_dir artifacts/airtag/bert/

The HuggingFace Trainer auto-detects torchrun's distributed environment;
LOCAL_RANK / WORLD_SIZE / RANK / MASTER_ADDR / MASTER_PORT are set by torchrun.

Sanity #2: training perplexity at end of epoch 3 should be < 50.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Use the datasets library for streaming-friendly loading.
from datasets import load_dataset
from transformers import (
    AutoTokenizer,
    AutoModelForMaskedLM,
    DataCollatorForLanguageModeling,
    Trainer,
    TrainingArguments,
)


def _detect_root() -> Path:
    for r in [Path("/path/to/repo"),
              Path("/path/to/work")]:
        if (r / "csgad_baseline").exists():
            return r
    raise FileNotFoundError("Could not detect repo root")


def tokenize_function(examples, tokenizer, max_length: int):
    return tokenizer(
        examples["text"],
        truncation=True,
        max_length=max_length,
        padding=False,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus_path", type=Path, default=None)
    ap.add_argument("--output_dir", type=Path, default=None)
    ap.add_argument("--base_model", type=str, default="bert-base-uncased")
    ap.add_argument("--mlm_probability", type=float, default=0.15)
    ap.add_argument("--num_train_epochs", type=float, default=3.0)
    ap.add_argument("--per_device_train_batch_size", type=int, default=32)
    ap.add_argument("--gradient_accumulation_steps", type=int, default=1)
    ap.add_argument("--learning_rate", type=float, default=5e-5)
    ap.add_argument("--max_seq_length", type=int, default=256)
    ap.add_argument("--save_steps", type=int, default=5000)
    ap.add_argument("--logging_steps", type=int, default=200)
    ap.add_argument("--warmup_steps", type=int, default=1000)
    ap.add_argument("--weight_decay", type=float, default=0.01)
    ap.add_argument("--fp16", action="store_true", default=True)
    ap.add_argument("--bf16", action="store_true", default=False)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--smoke", action="store_true",
                    help="Use first 5000 lines + 1 epoch + small batch")
    ap.add_argument("--num_workers", type=int, default=4)
    args = ap.parse_args()

    root = _detect_root()
    art_base = root / "csgad_baseline" / "baselines" / "airtag" / "artifacts"
    corpus_path = args.corpus_path or art_base / "train_text.txt"
    output_dir = args.output_dir or art_base / "bert"
    output_dir.mkdir(parents=True, exist_ok=True)

    is_rank0 = int(os.environ.get("LOCAL_RANK", 0)) == 0

    if is_rank0:
        print(f"[corpus]  {corpus_path}  exists={corpus_path.exists()}")
        print(f"[output]  {output_dir}")
        print(f"[args]    {vars(args)}")

    # ----- Tokenizer + model -----
    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForMaskedLM.from_pretrained(args.base_model)
    if is_rank0:
        print(f"[model]   {args.base_model}  "
              f"params={sum(p.numel() for p in model.parameters()):,}")

    # ----- Dataset -----
    raw = load_dataset(
        "text",
        data_files={"train": str(corpus_path)},
        cache_dir=str(art_base / "hf_cache"),
    )
    if args.smoke:
        raw["train"] = raw["train"].select(range(min(5000, len(raw["train"]))))
        args.num_train_epochs = 1
        args.per_device_train_batch_size = 8
        args.save_steps = 1000
        args.logging_steps = 50
    if is_rank0:
        print(f"[data]    {len(raw['train'])} lines  "
              f"sample: {raw['train'][0]['text'][:120]}...")

    tokenized = raw["train"].map(
        lambda ex: tokenize_function(ex, tokenizer, args.max_seq_length),
        batched=True,
        remove_columns=["text"],
        num_proc=max(1, args.num_workers),
        desc="tokenize",
    )

    collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=True,
        mlm_probability=args.mlm_probability,
    )

    # ----- Trainer -----
    training_args = TrainingArguments(
        output_dir=str(output_dir),
        overwrite_output_dir=False,
        num_train_epochs=args.num_train_epochs,
        per_device_train_batch_size=args.per_device_train_batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        weight_decay=args.weight_decay,
        warmup_steps=args.warmup_steps,
        save_steps=args.save_steps,
        save_total_limit=3,
        logging_steps=args.logging_steps,
        logging_first_step=True,
        fp16=args.fp16 and not args.bf16,
        bf16=args.bf16,
        dataloader_num_workers=max(1, args.num_workers),
        seed=args.seed,
        ddp_find_unused_parameters=False,
        report_to=[],
        save_safetensors=True,
        max_grad_norm=1.0,
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized,
        data_collator=collator,
        tokenizer=tokenizer,
    )

    train_result = trainer.train()
    if is_rank0:
        # Save final model + tokenizer
        final_dir = output_dir / "final"
        trainer.save_model(str(final_dir))
        tokenizer.save_pretrained(str(final_dir))
        print(f"[final]   saved to {final_dir}")

        # Sanity #2 reporting
        import math
        train_loss = train_result.training_loss
        ppl = math.exp(train_loss) if train_loss < 20 else float("inf")
        gate = ppl < 50
        print(f"[sanity §7 #2] train_loss={train_loss:.4f}  ppl≈{ppl:.2f}  "
              f"({'PASS' if gate else 'WARN — ppl > 50'})")
        # Persist a metrics blob
        import json
        (output_dir / "train_summary.json").write_text(json.dumps({
            "training_loss": float(train_loss),
            "perplexity_approx": float(ppl) if math.isfinite(ppl) else None,
            "metrics": train_result.metrics,
            "args": vars(args),
        }, indent=2, default=str))


if __name__ == "__main__":
    main()
