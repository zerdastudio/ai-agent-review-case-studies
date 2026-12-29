"""A recall whose query is embedded (by a backup of another size, under the same stamp) while the first memory of that
stamp is written: the vector is never checked against the size the stamp now has, and recall answers []."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from vector_memory import QUERY, EmbedderChain, MemoryStore

class Sized:
    def __init__(self, stamp, size): self.model_id, self.size = stamp, size
    async def embed(self, texts, kind): return [[1.0] * self.size for _ in texts]

class SlowQuery(Sized):
    """Answers with 2 numbers under the stamp of the 3-number model, and takes its time over a query."""
    def __init__(self, stamp, size):
        super().__init__(stamp, size)
        self.asked, self.go_on = asyncio.Event(), asyncio.Event()
    async def embed(self, texts, kind):
        if kind == QUERY:
            self.asked.set()
            await self.go_on.wait()
            return [[1.0] * 2 for _ in texts]
        return await super().embed(texts, kind)

async def go(d, crossing):
    first = SlowQuery("model@native", 3)          # documents: 3 numbers; this query: 2 (another model answered)
    chain = EmbedderChain([first, Sized("model@native", 3)])   # the next one gives the right size
    async with MemoryStore(os.path.join(d, f"{crossing}.db"), chain) as s:
        if crossing:
            question = asyncio.create_task(s.recall("base"))
            await first.asked.wait()
            await s.remember("base")
        else:
            await s.remember("base")
            question = asyncio.create_task(s.recall("base"))
            await first.asked.wait()
        first.go_on.set()
        return [h.text for h in await question], (await s.stats())["by_model"]

d = tempfile.mkdtemp()
try:
    after, crossed = asyncio.run(go(d, False)), asyncio.run(go(d, True))
finally:
    shutil.rmtree(d)
print("expected: the 2-number answer is refused, the next embedder is asked, recall finds ['base'] both times")
print("got, the memory was written before the recall:          ", after)
print("got, the memory was written while the query was embedded:", crossed)
assert after[0] == ["base"]
sys.exit(1 if crossed[0] != ["base"] else 0)
