"""candidates=0 gives the reranker 3k memories, and not k."""
import asyncio, logging, math, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import MemoryStore, calibrate
logging.disable(logging.CRITICAL)


def at(distance):
    """A unit vector at this cosine distance from [1, 0]."""
    c = 1.0 - distance
    return [c, math.sqrt(1.0 - c * c)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class During:
    """A reranker that keeps the order, while something else happens in the store."""
    def __init__(self, action=None):
        self.action, self.seen = action, 0

    async def rerank(self, query, documents):
        self.seen = len(documents)
        if self.action:
            await self.action()
        return [-float(i) for i in range(len(documents))]


async def go(path):
    table = {str(i): at(0.1 * i) for i in range(9)}
    async with MemoryStore(path, Table(table), update_distance=0.0001, merge_distance=0.0002) as s:
        for text in table:
            await s.remember(text)
        seen = {}
        for candidates in (-1, 0, 1, 2):
            reranker = During()
            await s.recall("0", k=2, reranker=reranker, candidates=candidates)
            seen[candidates] = reranker.seen
    print("expected: with k=2, candidates of -1, 0, 1 and 2 all send 2 documents to the reranker")
    print("got (candidates: documents sent):", seen)
    return seen[0] != 2


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
