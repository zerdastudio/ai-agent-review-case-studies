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
    table = {"base": [1.0, 0.0, 0.0], "similar": [0.8, 0.6, 0.0]}
    primary, backup = Table(dict(table), "primary@3"), Table({"base": [0.0, 0.0, 1.0]}, "backup@3")
    async def merger(old, new):      # the old text already says it all; the primary goes down meanwhile
        primary.table = {}
        return old
    async with vm.MemoryStore(os.path.join(folder, "m.db"), vm.EmbedderChain([primary, backup]),
                              update_distance=0.1, merge_distance=0.5, merger=merger) as s:
        await s.remember("base")
        done = []
        async def merge():
            done.append(await s.remember("similar"))
        hits = await s.recall("base", reranker=During(merge))
        now = await s.get(1)
    print("during the rerank:", done[0].op, "-> the file now holds the memory in", now["model_id"])
    print("expected: [] (the merge moved the memory to another space)")
    print("got:     ", hits)
    return done[0].op == "merge" and now["model_id"] == "backup@3" and bool(hits)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
