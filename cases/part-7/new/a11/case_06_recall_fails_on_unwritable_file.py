"""recall finds the answer, then loses it because the use counter cannot be written."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import calibrate as _calibrate_fn


class Table:
    """A small embedder: text -> vector, from a table."""
    def __init__(self, table, model_id):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def case(folder):
    import sqlite3
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("alpha beta gamma")
        other = sqlite3.connect(path, isolation_level=None)
        other.execute("BEGIN IMMEDIATE")               # another program is writing: reads are still allowed
        try:
            print("get and stats work meanwhile:", (await s.get(1))["text"], (await s.stats())["active"])
            try:
                hits = await s.recall("alpha beta gamma")
                print("expected one hit, got", len(hits))
                return False
            except sqlite3.OperationalError as e:
                print("expected one hit (or ValueError/EmbeddingError, the errors promised), got", type(e).__name__, e)
                return True
        finally:
            other.execute("ROLLBACK")
            other.close()


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(case(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
