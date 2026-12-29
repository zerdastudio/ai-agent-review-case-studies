"""A nonfinite NumPy vector gets accepted after its imaginary portion is discarded."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import warnings

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class InvalidEmbedder:
    model_id = "invalid@2"

    async def embed(self, texts, kind):
        return np.array([[complex(1.0, np.inf), 0.0j] for _ in texts])


async def run(folder):
    primary = InvalidEmbedder()
    backup = HashingEmbedder(8)
    path = folder / "memory.db"
    chain = EmbedderChain([primary, backup])
    async with MemoryStore(path, chain) as store:
        with warnings.catch_warnings(record=True) as emitted:
            warnings.simplefilter("always")
            decision = await store.remember("Client payments")
        with closing(sqlite3.connect(path)) as reader:
            stamp, blob = reader.execute("SELECT model_id, vector FROM memories").fetchone()
        saved = np.frombuffer(blob, dtype=np.float32).tolist()
        print(f"Expected: a vector containing 1+infj is rejected and {backup.model_id} stamps the memory")
        print(f"Got: decision {decision.model_id}, stored vector {saved} under {stamp}")
        if emitted:
            print(f"Warning: {emitted[0].message}")
        return int(decision.model_id == stamp == primary.model_id and saved == [1.0, 0.0])


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
