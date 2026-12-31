import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
import vector_memory

class Fixed:
    """A small offline embedder: a table from text to vector. An unknown text is a failed call."""
    def __init__(self, table, model_id="primary@2"):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

def finish(main):
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)

# Finite, non-zero vectors, representable in float32, are refused as "zeros (in float32)".
import numpy as np
def main(folder):
    v = [3e-30, 4e-30]
    print("as float32:", np.asarray(v, dtype=np.float32), "(not zero)")
    async def go():
        async with MemoryStore(os.path.join(folder, "m.db"), Fixed({"tiny": v})) as s:
            return await s.remember("tiny")
    print("expected: add (a list of finite numbers with some length to it)")
    try:
        print("got:", asyncio.run(go()).op)
        return False
    except EmbeddingError as e:
        print("got: EmbeddingError:", e)
        return True
finish(main)
