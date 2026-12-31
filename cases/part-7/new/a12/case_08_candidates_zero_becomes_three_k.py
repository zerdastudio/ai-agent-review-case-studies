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
    seen = []

    class Count:
        async def rerank(self, query, documents):
            seen.append(len(documents))
            return [float(i) for i in range(len(documents))]
    async with MemoryStore(db, HashingEmbedder()) as s:
        for t in ("invoice alpha", "invoice bravo delta", "invoice charlie echo golf", "zebra", "yacht"):
            await s.remember(t)
        one = [h.text for h in await s.recall("invoice alpha", k=1, reranker=Count(), candidates=-1)]
        zero = [h.text for h in await s.recall("invoice alpha", k=1, reranker=Count(), candidates=0)]
    print("expected: candidates=0, k=1 is raised to k: 1 document reranked, like candidates=-1:", seen[0], one)
    print("got:", seen[1], "documents reranked:", zero)
    return seen[1] != 1


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
