"""NumPy scalar arrays containing strings pass the vector checks."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.getLogger("vector_memory").disabled = True


class StringPayload:
    model_id = "string-payload@2"

    async def embed(self, texts, kind):
        # A wrapper supplied scalar arrays around values from a string-typed payload.
        return [[np.array("1.0"), np.array("0.0")] for _ in texts]


async def run(folder):
    fallback = HashingEmbedder(8)
    chain = EmbedderChain([StringPayload(), fallback])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        first = await store.remember("A bridge crosses the river")
        second = await store.remember("A laptop needs a new battery")
        stats = await store.stats()

    print(f"Expected fallback stamp for the string payload: {fallback.model_id}")
    print(f"Got stamps: {first.model_id}, {second.model_id}")
    print(f"Second operation: {second.op}")
    print(f"Stored spaces: {stats['by_model']}")
    return int(StringPayload.model_id in stats["by_model"])


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
