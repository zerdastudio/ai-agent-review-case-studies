"""recall loses a finished answer because it cannot write the use counter."""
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
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("Deploys are frozen on Fridays")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")          # another program is writing: reading is still possible
        try:
            print("reads that work meanwhile:", (await s.get(1))["text"], await s.history(1), (await s.stats())["active"])
            print("expected: 1 hit (recall is promised to raise only ValueError, EmbeddingError or StoreClosed)")
            try:
                print("got:     ", await s.recall("deploys frozen"))
                return False
            except sqlite3.OperationalError as e:
                print(f"got:      {type(e).__name__}: {e}")
                return True
        finally:
            other.rollback()
            other.close()


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
