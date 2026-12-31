import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
from vector_memory import (Calibration, EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore, calibrate)
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: a fixed vector for each text."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(db):
    v = [3e-25, 4e-25]
    print("the vector in float32:", np.asarray(v, dtype=np.float32), "- finite, not zero, direction (0.6, 0.8)")
    print("expected: the primary answers and its stamp is on the memory: primary")
    chain = EmbedderChain([Table({"a fact": v}, "primary"), Table({"a fact": [1.0, 0.0]}, "backup")])
    async with MemoryStore(db, chain) as s:
        d = await s.remember("a fact")
    print("got the stamp:", d.model_id)
    try:
        await EmbedderChain([Table({"a fact": v}, "primary")]).embed(["a fact"])
    except EmbeddingError as e:
        print("the reason given:", e)
    return d.model_id != "primary"


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
