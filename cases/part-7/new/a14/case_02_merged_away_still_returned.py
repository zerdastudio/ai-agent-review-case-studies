"""recall returns a memory that a merge moved to another space, when the merged text equals the old one."""
import asyncio, os, shutil, sqlite3, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.dont_write_bytecode = True

from vector_memory import EmbedderChain, MemoryStore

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
    primary, backup = Table({"old": [1., 0.], "new": [.8, .6], "q": [1., 0.]}, "primary@2"), Table({"old": [0., 1.]}, "backup@2")
    async def merger(old, new):      # the new text adds nothing: the merger keeps the old one
        primary.up = False           # and the primary goes down: the backup embeds the merged text
        return old
    async with MemoryStore(os.path.join(tmp, "m.db"), EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("old")
        async def merge():
            d = await s.remember("new")
            print("during the rerank:", d)
        hits = await s.recall("q", reranker=During(merge))
        return hits, await s.get(1)

tmp = tempfile.mkdtemp()
hits, row = asyncio.run(go(tmp))
print("in the file:", row)
finish(tmp, "[] (the merge moved memory 1 to backup@2)", hits, row["model_id"] == "backup@2" and hits != [])
