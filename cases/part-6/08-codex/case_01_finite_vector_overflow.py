"""Finite provider vectors overflow before the store can normalize them."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)


class ScaledEmbedder:
    model_id = "scaled@2"

    async def embed(self, texts, kind):
        scale = 1e20 if kind == "document" else 1.0
        return [[3 * scale, 4 * scale] for _ in texts]


async def check(folder):
    primary = ScaledEmbedder()
    chain = EmbedderChain([primary, HashingEmbedder(8)])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        decision = await store.remember("green lantern")
        hits = await store.recall("green lantern")
        actual = (decision.model_id, [hit.id for hit in hits])
        expected = (primary.model_id, [decision.memory_id])
        print(f"Expected stamp and recalled IDs: {expected}")
        print(f"Actual stamp and recalled IDs:   {actual}")
        return actual != expected


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        result = asyncio.run(check(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(result)
