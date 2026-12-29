import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)
from vector_memory import EmbeddingError, MemoryStore
from vector_memory import QUERY

class Sized:
    """One stamp; the model behind it now gives vectors of another size."""
    model_id = "model@native"
    def __init__(self, size):
        self.size, self.asked, self.go_on = size, None, None
    async def embed(self, texts, kind):
        if kind == QUERY and self.asked:       # the provider takes its time to answer the query
            self.asked.set()
            await self.go_on.wait()
        return [[1.0] * self.size for _ in texts]

async def go(d, recall_first):
    path = os.path.join(d, "m.db")
    async with MemoryStore(path, Sized(2)) as s:
        await s.remember("base")
    new = Sized(3)
    async with MemoryStore(path, new) as s:
        new.asked, new.go_on = asyncio.Event(), asyncio.Event()
        if recall_first:
            question = asyncio.create_task(s.recall("base"))
            await new.asked.wait()             # the query is with the embedder
            changed = await s.reembed(new)     # every memory gets the new size
        else:
            changed = await s.reembed(new)
            question = asyncio.create_task(s.recall("base"))
            await new.asked.wait()
        new.go_on.set()
        try:
            got = [h.text for h in await question]
        except EmbeddingError as e:
            got = f"EmbeddingError: {e}"
        return changed, (await s.stats())["by_model"], got

res = {}
for first in (False, True):
    d = tempfile.mkdtemp()
    try:
        res[first] = asyncio.run(go(d, first))
    finally:
        shutil.rmtree(d)
print("expected: the query vector and the memories in the file both have 3 numbers, so recall finds ['base']")
print("got, recall after the reembed:         ", res[False])
print("got, reembed while the query is embedded:", res[True])
sys.exit(1 if res[True][2] != ["base"] else 0)
