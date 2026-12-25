"""Opt-in local BERT pair classifier, one logit per input pair."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Any

from careerlens.application.ports.copilot import Card


@lru_cache(maxsize=1)
def model(digest: str) -> tuple[Any, Any]:
    import onnxruntime as ort
    from tokenizers import Tokenizer

    root = Path("artifacts/cross-encoder")
    tokenizer = (root / "tokenizer.json").read_bytes()
    weights = (root / "model.onnx").read_bytes()
    if sha256(tokenizer + weights).hexdigest() != digest:
        raise ValueError("Unapproved cross-encoder")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    return Tokenizer.from_file(str(root / "tokenizer.json")).compile(), ort.InferenceSession(
        weights, options, providers=["CPUExecutionProvider"]
    )


def score(digest: str, question: str, cards: list[Card]) -> list[float]:
    import numpy as np

    tokenizer, session = model(digest)
    pairs = [tokenizer.encode((question, c.quote)) for c in cards]
    width = max(sum(p.attention_mask) for p in pairs)
    if width > 256 or len(pairs) > 10:
        raise ValueError("Pair budget exceeded")
    fields = {"input_ids": "ids", "attention_mask": "attention_mask", "token_type_ids": "type_ids"}
    inputs = {
        i.name: np.asarray(
            [getattr(p, fields[i.name])[:width] + [0] * max(0, width - len(p.ids)) for p in pairs],
            dtype=np.int64,
        )
        for i in session.get_inputs()
    }
    logits = np.asarray(session.run(None, inputs)[0]).reshape(len(cards))
    if not np.isfinite(logits).all():
        raise ValueError("Invalid reranker output")
    return [float(v) for v in logits]
