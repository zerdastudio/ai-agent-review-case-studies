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
    t = {"fact": [1.0, 0.0], "fact again": [1.0, 0.0]}
    async with MemoryStore(db, Table(t)) as s:
        await s.remember("fact")

        class During:
            async def rerank(self, query, documents):
                await s.remember("fact again")      # an update: confidence 0.5 -> 0.55
                return [1.0] * len(documents)
        [hit] = await s.recall("fact", reranker=During())
        now = (await s.get(1))["confidence"]
    print("expected: the hit has the confidence in the file:", now)
    print("got:", hit.confidence)
    return hit.confidence != now


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
