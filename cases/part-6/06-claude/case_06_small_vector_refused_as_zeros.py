"""A vector of small numbers that float32 does hold is refused as "one of zeros (in float32)"."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import *


class Small:
    def __init__(self, scale):
        self.model_id, self.scale = "small", scale

    async def embed(self, texts, kind):
        return [[3 * self.scale, 4 * self.scale] for _ in texts]


async def go(d):
    async with MemoryStore(os.path.join(d, "a.db"), Small(1e-20)) as s:
        print("control, [3e-20, 4e-20]:", (await s.remember("The client pays invoices")).op)
    kept = np.array([3e-25, 4e-25], dtype=np.float32)
    print("[3e-25, 4e-25] in float32:", kept, "| zeros:", int((kept == 0).sum()))
    print("expected: add (finite numbers, not zeros in float32)")
    async with MemoryStore(os.path.join(d, "b.db"), Small(1e-25)) as s:
        try:
            print("got:     ", (await s.remember("The client pays invoices")).op)
            return 0
        except EmbeddingError as e:
            print("got:      EmbeddingError:", e)
            return 1
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
