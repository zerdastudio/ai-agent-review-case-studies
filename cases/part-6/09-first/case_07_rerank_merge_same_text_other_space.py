"""A memory that a merge moved to another space comes back as a hit of the old one, if the merged text is the old text."""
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


from vector_memory import EmbedderChain


async def run_once(path, merged_text):
    primary = Table({"base": at(0), "similar": at(0.2)}, "primary@2")
    backup = Table({"base": at(1.0), "merged": at(1.0)}, "backup@2")

    async def merger(old, new):
        primary.table = {}          # the primary goes down while the merger works
        return merged_text
    async with MemoryStore(path, EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("base")
        ops = []

        async def merge():
            ops.append((await s.remember("similar")).op)
        hits = await s.recall("base", reranker=During(merge))
        return ops, [(h.text, h.model_id, h.distance) for h in hits], (await s.get(1))["model_id"]


async def go(path):
    control = await run_once(path + "1", "merged")
    print("merged into a new text   (op, hits, stamp in the file):", *control)
    ops, hits, stamp = await run_once(path + "2", "base")
    print("merged, old text is kept (op, hits, stamp in the file):", ops, hits, stamp)
    print("expected in both: no hit, the merge moved the memory to backup@2")
    return ops == ["merge"] and stamp == "backup@2" and bool(hits)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
