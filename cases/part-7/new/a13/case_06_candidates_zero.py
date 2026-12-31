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
    async with vm.MemoryStore(os.path.join(folder, "m.db"), vm.HashingEmbedder()) as s:
        for t in ("red apple", "green bicycle", "yellow submarine", "white house"):
            await s.remember(t)
        seen = {}
        for c in (0, 1):
            r = During()
            await s.recall("red apple", k=1, reranker=r, candidates=c)
            seen[c] = r.seen
    print("expected: with k=1, candidates=0 is raised to k: the reranker sees 1 document, as with candidates=1")
    print("got:      documents seen by candidates value:", seen)
    return seen[0] != 1


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
