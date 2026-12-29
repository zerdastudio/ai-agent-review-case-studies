"""A memory that a merge moved to another space during the rerank is returned, if its text stayed the same."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
from vector_memory import *

OLD, NEW = "The client pays invoices within 30 days", "The client pays invoices"


class Main:
    model_id, calls_left = "main", 99
    async def embed(self, texts, kind):
        if self.calls_left <= 0: raise ConnectionError("down")
        self.calls_left -= 1
        return [[1., 0.] if t != NEW else [.8, .6] for t in texts]


class Backup:
    model_id = "backup"
    async def embed(self, texts, kind): return [[0., 1.] for _ in texts]


class Slow:
    def __init__(self, act): self.act = act
    async def rerank(self, q, docs):
        await self.act()
        return [1.0] * len(docs)


async def one(path, merged):
    main = Main()
    async def merger(old, new): return merged
    async with MemoryStore(path, EmbedderChain([main, Backup()]), merger=merger) as s:
        await s.remember(OLD)
        async def act():
            main.calls_left = 1            # the new text is embedded, then the provider goes down
            x = await s.remember(NEW)
            assert x.op == "merge" and x.model_id == "backup", x
        hits = await s.recall("when does the client pay", reranker=Slow(act))
        return hits, await s.get(1)


async def go(d):
    other, _ = await one(os.path.join(d, "a.db"), OLD + ".")
    print("merge that rewrites the text and moves it to 'backup':", other)
    hits, row = await one(os.path.join(d, "b.db"), OLD)
    print("merge that keeps the old text (it says it all) and moves it to 'backup':")
    print("expected: [] (left out: it is in another space)")
    print("got:     ", hits, "| in the file:", row["model_id"])
    return 1 if hits and not other and row["model_id"] == "backup" else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
