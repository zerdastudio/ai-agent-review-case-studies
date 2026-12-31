"""candidates=0 sends 3k documents to the reranker instead of k."""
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


class Counts:
    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [1.0] * len(documents)

async def go(tmp):
    table = {str(i): [1.0 if j == i else 0.0 for j in range(8)] for i in range(8)}
    seen = {}
    async with MemoryStore(os.path.join(tmp, "m.db"), Table(table, "t@8")) as s:
        for t in table:
            await s.remember(t)
        for c in (-1, 0, 1, 2):
            r = Counts()
            await s.recall("0", k=2, reranker=r, candidates=c)
            seen[c] = r.seen
    return seen

tmp = tempfile.mkdtemp()
seen = asyncio.run(go(tmp))
finish(tmp, "k=2: candidates -1, 0, 1 and 2 all give the reranker 2 documents", seen, seen[0] != 2)
