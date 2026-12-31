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
    async with MemoryStore(db, HashingEmbedder(), reinforce=0.3) as s:
        await s.remember("the client pays invoices monthly")

        class Slow:
            async def rerank(self, query, documents):
                await s.remember("the client pays invoices monthly")   # reinforced while the reranker works
                return [1.0] * len(documents)
        [hit] = await s.recall("client invoices", reranker=Slow())
        row = await s.get(hit.id)
    print("expected confidence (what the file holds):", row["confidence"])
    print("got Hit.confidence:                       ", hit.confidence)
    return abs(hit.confidence - row["confidence"]) > 1e-9


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
