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
    path = os.path.join(folder, "m.db")
    async with vm.MemoryStore(path, vm.HashingEmbedder()) as s:
        await s.remember("The client pays late")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")     # another program is writing: SQLite still lets everyone read
        try:
            print("get and stats read the file:", (await s.get(1))["text"], (await s.stats())["active"])
            print("expected: recall returns the memory, or raises ValueError / EmbeddingError")
            try:
                got = await s.recall("client pays")
                bad = False
            except Exception as e:
                got, bad = f"{type(e).__name__}: {e}", not isinstance(e, (ValueError, vm.EmbeddingError))
            print("got:     ", got)
        finally:
            other.rollback()
            other.close()
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
