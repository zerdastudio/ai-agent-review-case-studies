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
        await s.remember("The client pays late")
        await s.forget(1, "user asked")
        await s.forget(1, "cleanup")
        rows = [(h["text"], h["reason"]) for h in await s.history(1)]
    print("expected: one entry, the only text the memory ever had: [('The client pays late', 'user asked')]")
    print("got:     ", rows)
    return len(rows) != 1


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
