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


async def go():
    async with MemoryStore(db, HashingEmbedder(64)) as s:
        await s.remember("the client pays in 30 days")
        await s.forget(1, "user asked")
        await s.forget(1, "cleanup")                # already forgotten: nothing changes
        h = await s.history(1)
    print("expected: the memory had 1 text and was forgotten once: 1 row in its history")
    print("got:", [(r["text"], r["reason"]) for r in h])
    return len(h) != 1


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
