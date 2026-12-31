import asyncio, os, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "m.db")


class Table:
    """A small embedder: the vectors it is told to give, by text."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


import sqlite3


async def go():
    async with MemoryStore(db, HashingEmbedder(64)) as s:
        await s.remember("the client pays in 30 days")
    other = sqlite3.connect(db, isolation_level=None)
    other.execute("BEGIN IMMEDIATE")                # another program is writing: readers can still read
    s = MemoryStore(db, HashingEmbedder(64))
    try:
        print("stats and get can read the file:", await s.stats(), (await s.get(1))["text"])
        print("expected: recall returns the memory (it is a read)")
        try:
            print("got:", [h.text for h in await s.recall("when does the client pay")])
            return False
        except sqlite3.OperationalError as e:
            print("got: sqlite3.OperationalError:", e)
            return True
    finally:
        other.execute("ROLLBACK")
        other.close()
        await s.close()


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
