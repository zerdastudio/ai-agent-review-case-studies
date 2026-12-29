"""A complex NumPy reply is silently projected onto the real axis."""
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


class Provider:
    model_id = "provider@2"

    async def embed(self, texts, kind):
        return [
            [1.0, 0.0] if text == "existing fact" else
            [np.complex64(complex(1.0, float("inf"))), np.complex64(3.0j)]
            for text in texts
        ]


async def reproduce(folder):
    fallback = HashingEmbedder(name="backup")
    chain = EmbedderChain([Provider(), fallback])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        original = await store.remember("existing fact")
        with warnings.catch_warnings(record=True) as cast_warnings:
            warnings.simplefilter("always")
            decision = await store.remember("new unrelated fact")
        confidence = (await store.get(original.memory_id))["confidence"]
        active = (await store.stats())["active"]
        print(f"Expected add through {fallback.model_id}; original confidence 0.5; 2 active rows")
        print(f"Got {decision.op} through {decision.model_id}; original confidence {confidence}; {active} active row(s)")
        print("Cast warnings:", [str(item.message) for item in cast_warnings])
        return decision.op == "update" and decision.model_id == Provider.model_id and confidence > 0.5 and active == 1


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
