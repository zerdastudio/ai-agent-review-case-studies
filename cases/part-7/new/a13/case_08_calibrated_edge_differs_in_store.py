import asyncio, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
import vector_memory as vm


class Table:
    """A small offline embedder: answers from a table, fails on a text it does not know."""
    def __init__(self, table, model_id):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class During:
    """A reranker that lets something else happen while it works."""
    def __init__(self, what=None):
        self.what, self.seen = what, None

    async def rerank(self, query, documents):
        self.seen = len(documents)
        if self.what:
            await self.what()
        return [1.0] * len(documents)


async def main(folder):
    rng = np.random.default_rng(1)
    base = rng.normal(size=256)
    table = {"fact": base.tolist(), "para": (base + 0.05 * rng.normal(size=256)).tolist()}
    others = [f"other {i}" for i in range(60)]
    for t in others:
        table[t] = (base + 0.9 * rng.normal(size=256)).tolist()
    for i in range(7):
        table[f"filler {i}"] = rng.normal(size=256).tolist()
    e = Table(table, "t@256")
    async def merger(old, new):
        return old
    wrong = []
    for n, t in enumerate(others):
        pairs = dict(paraphrases=[("fact", "para")], unrelated=[("fact", t)])
        edge = (await vm.calibrate(e, **pairs)).worst("unrelated", min)
        approved = (await vm.calibrate(e, **pairs, merge_distance=edge)).problems == []
        async with vm.MemoryStore(os.path.join(folder, f"{n}.db"), e, update_distance=0.01, merge_distance=edge,
                                  merger=merger) as s:
            for f in ["fact"] + [f"filler {i}" for i in range(7)]:
                await s.remember(f)
            d = await s.remember(t)
        if approved and d.op == "merge":
            wrong.append((t, edge, d.distance))
    print("expected: a merge_distance calibrate approves never merges the unrelated pair it was checked on: 0 merged")
    print(f"got:      {len(wrong)} of {len(others)} merged; first (text, calibrate's distance, store's):", wrong[:1])
    return bool(wrong)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
