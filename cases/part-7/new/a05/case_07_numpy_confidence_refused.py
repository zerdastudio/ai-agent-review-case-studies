"""remember refuses a confidence of 0.5 when it is a numpy float32."""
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
    async with MemoryStore(path, HashingEmbedder()) as s:
        print("np.float64(0.5):", (await s.remember("Deploys are frozen on Fridays.", confidence=np.float64(0.5))).op)
        print("expected: np.float32(0.5), inside 0-1, is accepted too")
        try:
            d = await s.remember("The client pays within 30 days.", confidence=np.float32(0.5))
            print("got:     ", d.op)
            return False
        except ValueError as e:
            print("got:      ValueError:", e)
            return True

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
