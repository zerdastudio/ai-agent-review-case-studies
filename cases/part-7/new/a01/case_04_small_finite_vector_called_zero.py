"""A finite, non-zero vector is refused as 'zeros' because its float32 norm underflows."""
import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder that answers from a table of vectors."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go(path):
    import numpy as np
    small = [3e-25, 4e-25]
    print(f"in float32 the vector is {np.asarray(small, dtype=np.float32).tolist()}: finite, not zero")
    chain = EmbedderChain([Table({"a fact": small}, "primary@2"), Table({"a fact": [1.0, 0.0]}, "backup@2")])
    async with MemoryStore(path, chain) as s:
        d = await s.remember("a fact")
    print("expected: stamp primary@2, the first embedder with finite vectors of the right number and length")
    print(f"got:      stamp {d.model_id}")
    try:
        await EmbedderChain(chain.embedders[:1]).embed(["a fact"])
    except Exception as e:
        print(f"          alone it gives {type(e).__name__}: {e}")
    return d.model_id != "primary@2"


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
