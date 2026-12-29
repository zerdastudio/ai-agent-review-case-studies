"""A NumPy vector component with a NaN imaginary part is accepted as finite."""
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


class Primary:
    model_id = "primary@2"

    async def embed(self, texts, kind):
        malformed = np.complex64(complex(1.0, float("nan")))
        return [[1.0, 0.0] if text == "anchor" else [malformed, 0.0] for text in texts]


async def reproduce(folder):
    fallback = HashingEmbedder(8)
    chain = EmbedderChain([Primary(), fallback])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        await store.remember("anchor")
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            result = await store.remember("unrelated report")
        active = (await store.stats())["active"]

    print(f"Expected: add using {fallback.model_id} and 2 active memories.")
    print(f"Got: {result.op} using {result.model_id} and {active} active memories.")
    return (result.op, result.model_id, active) == ("update", Primary.model_id, 1)


logging.disable(logging.CRITICAL)
folder = Path(tempfile.mkdtemp())
try:
    defect = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)
raise SystemExit(int(defect))
