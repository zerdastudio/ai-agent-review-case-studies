"""The chain takes a vector of complex numbers (dropping half of each) and a raw byte buffer as good answers."""
import asyncio, logging, math, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.disable(logging.CRITICAL)
warnings.simplefilter("ignore")


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class Broken:
    model_id = "primary"

    def __init__(self, vector):
        self.vector = vector

    async def embed(self, texts, kind):
        return [self.vector for _ in texts]


async def go(path):
    bad = False
    raw = np.array([1.0, 0.0], dtype=np.float32).tobytes()
    for name, vector in (("bytes (control)", raw), ("memoryview of the same bytes", memoryview(raw)),
                         ("complex numbers", np.array([1 + 5j, 2 - 7j]))):
        chain = EmbedderChain([Broken(vector), Table({"base": [1.0, 0.0]}, "backup")])
        async with MemoryStore(path + name[:3], chain) as s:
            d = await s.remember("base")
        vectors, _ = await chain.embed(["base"])
        print(f"{name}: expected the backup to answer; got {d.model_id}, vector {vectors[0]}")
        bad |= d.model_id != "backup"
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
