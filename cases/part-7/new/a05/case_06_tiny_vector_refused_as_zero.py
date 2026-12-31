"""The chain refuses finite, non-zero float32 vectors as 'zeros', and stamps the text with the fallback."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate

class Table:
    """A small embedder that answers from a table; with an empty table it is down."""
    def __init__(self, table, model_id):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(distance):
    """A unit vector at this cosine distance from [1, 0]."""
    c = 1.0 - distance
    return [c, (1.0 - c * c) ** 0.5]

import numpy as np
async def main(path):
    vector = [3e-30, 4e-30]
    print("in float32:", np.asarray(vector, dtype=np.float32), "all finite and not zero")
    chain = EmbedderChain([Table({"hello": vector}, "primary@2"), HashingEmbedder(8)])
    async with MemoryStore(path, chain) as s:
        d = await s.remember("hello")
    from vector_memory.store import _unit
    print("the store's own _unit() of it:", _unit(vector))
    print("expected: stamped primary@2 (one finite vector for one text)")
    print("got:      stamped", d.model_id)
    return d.model_id != "primary@2"

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
