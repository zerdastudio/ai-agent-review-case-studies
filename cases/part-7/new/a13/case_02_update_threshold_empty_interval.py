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


def line(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


async def main(folder):
    e = Table({"fact": [1.0, 0.0], "para": line(0.1), "typo": line(0.2), "other": line(0.8)}, "t@2")
    pairs = dict(duplicates=[("fact", "typo")], paraphrases=[("fact", "para")], unrelated=[("fact", "other")])
    ops = {}
    async def merger(old, new):
        return old
    for text in ("typo", "para", "other"):
        async with vm.MemoryStore(os.path.join(folder, text + ".db"), e, update_distance=0.3, merge_distance=0.5,
                                  merger=merger) as s:
            await s.remember("fact")
            ops[text] = (await s.remember(text)).op
    print("the store with update 0.3, merge 0.5 decides:", ops)
    fits = ops == {"typo": "update", "para": "update", "other": "add"}
    result = await vm.calibrate(e, **pairs, update_distance=0.3, merge_distance=0.5)
    free = await vm.calibrate(e, **pairs)
    print("without thresholds, problems:", free.problems)
    print("expected: no problem (duplicate -> update, paraphrase -> merge or update, unrelated -> add)")
    print("got:     ", result.problems)
    refused = [u for u in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.7)
               if (await vm.calibrate(e, **pairs, update_distance=u)).problems]
    print("update distances refused, out of 8 tried from 0.05 to 0.7:", refused)
    return fits and not free.problems and bool(result.problems)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
