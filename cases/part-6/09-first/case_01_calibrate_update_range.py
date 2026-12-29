"""calibrate rejects an update_distance with which the store treats every measured pair as the README says."""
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
    # distances: duplicate 0.20, paraphrases 0.10 and 0.30, unrelated 0.80
    table = {"base": at(0), "dup": at(0.20), "para near": at(0.10), "para far": at(0.30), "unrelated": at(0.80)}
    result = await calibrate(Table(table), duplicates=[("base", "dup")],
                             paraphrases=[("base", "para near"), ("base", "para far")],
                             unrelated=[("base", "unrelated")], update_distance=0.25, merge_distance=0.55)

    async def merger(old, new):
        return "base"
    ops = {}
    for i, text in enumerate(("dup", "para near", "para far", "unrelated")):
        async with MemoryStore(f"{path}{i}", Table(table), update_distance=0.25, merge_distance=0.55,
                               merger=merger) as s:
            await s.remember("base")
            ops[text] = (await s.remember(text)).op
    print("the store with these thresholds:", ops)
    fits = ops == {"dup": "update", "para near": "update", "para far": "merge", "unrelated": "add"}
    print("expected: duplicate update, paraphrases merge (or update), unrelated add, so no problem; that is what "
          "the store does:", fits)
    print("got problems:", result.problems)
    print(result.report().splitlines()[-1])
    return fits and bool(result.problems)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
