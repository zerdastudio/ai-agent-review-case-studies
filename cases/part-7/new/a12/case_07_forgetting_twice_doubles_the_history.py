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
    async with MemoryStore(db, HashingEmbedder()) as s:
        await s.remember("the client pays invoices monthly")
        await s.forget(1, "user asked")
        await s.forget(1, "cleanup")
        got = [(h["text"], h["reason"]) for h in await s.history(1)]
    print("expected: one entry, the memory had one text and was forgotten once")
    print("got:", got)
    return len(got) != 1


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
