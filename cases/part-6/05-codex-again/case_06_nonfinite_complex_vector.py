import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
import warnings

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Embedder:
    model_id = "provider@2"

    async def embed(self, texts, kind):
        vectors = {
            "invoice is unpaid": [1.0, 0.0],
            "server failed": np.array([complex(1, float("inf")), 0.0]),
        }
        return [vectors[text] for text in texts]


async def reproduce(path):
    backup = HashingEmbedder(32)
    async with MemoryStore(str(path), EmbedderChain([Embedder(), backup])) as store:
        first = await store.remember("invoice is unpaid")
        second = await store.remember("server failed")
        active = (await store.stats())["active"]
        row = await store.get(first.memory_id)
    print(f"Expected: reject the non-finite vector, add under {backup.model_id}, active=2.")
    print(f"Got: {second.op} under {second.model_id}, active={active}, retained text={row['text']!r}.")
    return second.op == "update" and second.model_id == "provider@2" and active == 1


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    warnings.filterwarnings("ignore", message="Casting complex values to real discards the imaginary part")
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder / "memory.db"))
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
