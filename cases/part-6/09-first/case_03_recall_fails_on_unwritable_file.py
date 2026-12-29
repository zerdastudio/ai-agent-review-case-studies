"""recall loses its answer when the file cannot be written just now: the use counter raises sqlite3's error."""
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
    async with MemoryStore(path, Table({"base": at(0)})) as s:
        await s.remember("base")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")      # another program is writing; readers are still allowed
        try:
            print("reads work meanwhile: stats", await s.stats(), "get", (await s.get(1))["text"])
            print("expected from recall: the hit 'base' (or ValueError / EmbeddingError, all the README promises)")
            try:
                hits = await s.recall("base")
                print("got:", [h.text for h in hits])
                return False
            except sqlite3.OperationalError as e:
                print("got: sqlite3.OperationalError:", e)
                return True
        finally:
            other.rollback()
            other.close()


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
