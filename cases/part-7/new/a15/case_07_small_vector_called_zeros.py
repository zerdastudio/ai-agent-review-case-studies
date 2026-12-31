"""A finite, non-zero answer (non-zero in float32 too) is refused as "zeros": the memory leaves its space."""
import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)
FACT = "client pays invoices monthly"


class Scaled:
    """The same directions as HashingEmbedder, with a length of `scale`."""
    model_id = "primary"

    def __init__(self):
        self.scale = 1.0

    async def embed(self, texts, kind):
        return [[x * self.scale for x in v] for v in await HashingEmbedder(64).embed(texts, kind)]


async def main(folder):
    primary = Scaled()
    async with MemoryStore(folder + "/m.db", EmbedderChain([primary, HashingEmbedder(64, name="backup")])) as s:
        await s.remember(FACT)
        primary.scale = 1e-25
        sent = np.asarray((await primary.embed([FACT], "document"))[0], dtype=np.float32)
        print("the primary's second answer, in float32: finite:", bool(np.isfinite(sent).all()),
              "| non-zero numbers:", int(np.count_nonzero(sent)))
        again = await s.remember(FACT)
        stats = await s.stats()
    print("expected: update #1 in space primary (same text, same direction, same model)")
    print(f"got:      {again.op} #{again.memory_id} in space {again.model_id}; by_model: {stats['by_model']}")
    try:
        await EmbedderChain([primary]).embed([FACT])
    except Exception as e:
        print("without a backup:", type(e).__name__, "-", e)
    return again.op != "update" and np.count_nonzero(sent) > 0


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
