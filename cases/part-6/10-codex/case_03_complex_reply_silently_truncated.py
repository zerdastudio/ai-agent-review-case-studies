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

logging.disable(logging.CRITICAL)


class ComplexReply:
    model_id = "complex@2"

    async def embed(self, texts, kind):
        return [np.array([1j if t == "apple" else -1j, 1], dtype=np.complex64) for t in texts]


async def reproduce(folder):
    backup = HashingEmbedder(8)
    chain = EmbedderChain([ComplexReply(), backup])
    async with MemoryStore(folder / "memory.db", chain) as store:
        first = await store.remember("apple")
        second = await store.remember("banana")
        return backup.model_id, [first.model_id, second.model_id], second.op, (await store.stats())["active"]


folder = Path(tempfile.mkdtemp())
try:
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        backup, stamps, second_op, active = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print(f"Expected: stamps={[backup, backup]!r}, second operation='add', active=2.")
print(f"Got: stamps={stamps!r}, second operation={second_op!r}, active={active}, "
      f"warnings={sorted({warning.category.__name__ for warning in captured})}")
sys.exit(1 if stamps == ["complex@2", "complex@2"] and second_op == "update" and active == 1 else 0)
