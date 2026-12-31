"""recall throws its answer away when the use counter cannot be written."""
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

import sqlite3
async def main(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("The client pays invoices within 30 days.")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")        # another program is writing; readers are not blocked by this
        try:
            print("get() meanwhile:", (await s.get(1))["text"])
            print("expected: recall returns the memory (or raises ValueError / EmbeddingError)")
            try:
                got = await s.recall("client invoices")
                print("got:     ", got)
                return False
            except (ValueError, vector_memory.EmbeddingError) as e:
                print("got:     ", repr(e))
                return False
            except sqlite3.OperationalError as e:
                print("got:     ", repr(e))
                return True
        finally:
            other.rollback()
            other.close()

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
