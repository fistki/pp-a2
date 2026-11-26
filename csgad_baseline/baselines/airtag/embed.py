"""AIRTAG embedding: pretrained BERT forward → [CLS] hidden state.

Per spec/03_airtag_spec.md §4.3:
  - Use the [CLS] token's final-layer hidden state (768-dim for bert-base-uncased)
  - no_grad + half-precision for throughput
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer


def load_bert(ckpt_dir: Path, device: str = "cuda",
              dtype: torch.dtype = torch.float16
              ) -> tuple[AutoModel, AutoTokenizer]:
    """Load tokenizer + encoder (no LM head, we only need representations).
    AutoModel returns BertModel for bert-base; final hidden state is at
    output.last_hidden_state.
    """
    tokenizer = AutoTokenizer.from_pretrained(str(ckpt_dir))
    model = AutoModel.from_pretrained(str(ckpt_dir))
    model = model.to(device=device, dtype=dtype)
    model.eval()
    return model, tokenizer


@torch.no_grad()
def embed_texts(
    texts: list[str],
    model,
    tokenizer,
    max_seq_length: int = 256,
    batch_size: int = 64,
    device: str = "cuda",
) -> np.ndarray:
    """Forward each text through BERT, return (n, hidden_dim) ndarray of
    the [CLS] (token 0) final-layer hidden state.
    """
    n = len(texts)
    if n == 0:
        return np.empty((0, model.config.hidden_size), dtype=np.float32)
    out = np.empty((n, model.config.hidden_size), dtype=np.float32)
    for start in range(0, n, batch_size):
        end = min(start + batch_size, n)
        enc = tokenizer(
            texts[start:end],
            padding=True,
            truncation=True,
            max_length=max_seq_length,
            return_tensors="pt",
        )
        enc = {k: v.to(device) for k, v in enc.items()}
        outputs = model(**enc)
        cls = outputs.last_hidden_state[:, 0, :].float().cpu().numpy()
        out[start:end] = cls
    return out
