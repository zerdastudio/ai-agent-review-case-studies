"""Forgetting a forgotten memory adds a change that never happened to its history."""
import asyncio, os, shutil, sqlite3, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.dont_write_bytecode = True

from vector_memory import MemoryStore

def finish(tmp, expected, got, defect):
    shutil.rmtree(tmp, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "ok")
    sys.exit(1 if defect else 0)


class Table:
    """A small offline embedder: text -> vector. Fails when `up` is False."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id, self.up = table, model_id, True
    async def embed(self, texts, kind):
        if not self.up:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


class During:
    """A reranker during whose work something else happens in the store."""
    def __init__(self, action):
        self.action = action
    async def rerank(self, query, documents):
        await self.action()
        return [1.0] * len(documents)


async def go(tmp):
    async with MemoryStore(os.path.join(tmp, "m.db"), Table({"fact": [1., 0.]})) as s:
        await s.remember("fact")
        await s.forget(1, "user asked")
        await s.forget(1)                    # already forgotten: nothing changes
        return await s.history(1)

tmp = tempfile.mkdtemp()
h = asyncio.run(go(tmp))
finish(tmp, "1 entry: the memory had one text and was forgotten once", [(e["text"], e["reason"]) for e in h], len(h) != 1)
