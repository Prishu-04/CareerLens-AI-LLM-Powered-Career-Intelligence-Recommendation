"""Verified local CPU inference; training and deployment builds may fetch pinned weights."""

import math
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

from careerlens.domain.ranking import DIMENSION, EMBEDDING

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
FILES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "onnx/model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
}
ROOT = Path("artifacts/minilm")


def verify(folder: Path, fetch: bool = False) -> None:
    for name, expected in FILES.items():
        path = folder / Path(name).name
        if fetch and not path.exists():
            folder.mkdir(parents=True, exist_ok=True)
            url = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}/{name}"
            with urlopen(url, timeout=120) as response:
                data = response.read()
            if sha256(data).hexdigest() != expected:
                raise ValueError("Unexpected MiniLM download")
            path.write_bytes(data)
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Incompatible embedding files")


def validate(vector: list[float], version: str) -> None:
    if (
        version != EMBEDDING
        or len(vector) != DIMENSION
        or not all(map(math.isfinite, vector))
        or not math.isclose(math.hypot(*vector), 1, abs_tol=1e-5)
    ):
        raise ValueError("Incompatible embedding")


class MiniLM:
    version = EMBEDDING

    def __init__(self, folder: Path = ROOT):
        verify(folder)
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json")).compile()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts: list[str]) -> list[list[float]]:
        import numpy as np

        vectors = []
        for start in range(0, len(texts), 16):
            batch = [self.tokenizer.encode(s) for s in texts[start : start + 16]]
            length = max(sum(t.attention_mask) for t in batch)
            inputs = {
                name: np.array([getattr(t, field)[:length] for t in batch], dtype=np.int64)
                for name, field in [
                    ("input_ids", "ids"),
                    ("attention_mask", "attention_mask"),
                    ("token_type_ids", "type_ids"),
                ]
            }
            hidden = np.asarray(self.session.run(["last_hidden_state"], inputs)[0])
            pooled = (hidden * inputs["attention_mask"][:, :, None]).sum(axis=1)
            for row in pooled:
                vector = (row / np.linalg.norm(row)).tolist()
                validate(vector, self.version)
                vectors.append(vector)
        return vectors


@lru_cache(maxsize=1)
def local_encoder() -> MiniLM:
    return MiniLM()
