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


class Last:
    """Prefers the last document it is given, and remembers how many it saw."""
    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [float(i) for i in range(len(documents))]


async def go():
    t = {"a": [1.0, 0.0], "b": [0.8, 0.6], "c": [0.0, 1.0], "d": [-1.0, 0.0]}
    async with MemoryStore(db, Table(t), update_distance=0.01, merge_distance=0.02) as s:
        for x in t:
            await s.remember(x)
        r = Last()
        out = {}
        for c in (-1, 0, 1):
            [hit] = await s.recall("a", k=1, reranker=r, candidates=c)
            out[c] = (r.seen, hit.text)
    print("expected: candidates=-1, 0 and 1 with k=1 all rerank 1 document (raised to k), and return 'a'")
    print("got (documents reranked, hit):", out)
    return out[0] != (1, "a")


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
