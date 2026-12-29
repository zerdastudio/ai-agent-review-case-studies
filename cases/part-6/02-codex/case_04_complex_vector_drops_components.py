"""A non-real vector is silently projected onto the real axis and used to dedup."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
import warnings

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Primary:
    model_id = "primary@2"

    async def embed(self, texts, kind):
        return [[1.0, 0.0] if text == "existing" else np.array([1.0, 100j]) for text in texts]


class Backup:
    model_id = "backup@2"

    async def embed(self, texts, kind):
        return [[0.0, 1.0] for _ in texts]


async def reproduce(folder):
    chain = vm.EmbedderChain([Primary(), Backup()])
    async with vm.MemoryStore(str(folder / "memory.db"), chain) as store:
        await store.remember("existing")
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always")
            decision = await store.remember("different fact")
        rows = (await store.stats())["by_model"]
    print("Expected: reject the complex primary vector and add the fact under backup@2")
    print(f"Got: {decision.op} under {decision.model_id}; distances and spaces: {decision.distance}, {rows}")
    print(f"NumPy warnings: {[str(warning.message) for warning in captured]}")
    return decision.op == "update" and decision.model_id == "primary@2" and rows == {"primary@2": 1}


if __name__ == "__main__":
    logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
