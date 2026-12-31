"""During a reembed, in a chain with a fallback, a query does not go where a new memory goes."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
N = 10


class Same(HashingEmbedder):
    """Two endpoints that give different sizes under one stamp."""
    def __init__(self, dims):
        super().__init__(dims)
        self.model_id = "main"


class Pausing(Same):
    """The new embedder, that stops before its last question until told to go on."""
    def __init__(self, dims):
        super().__init__(dims)
        self.count, self.reached, self.go = 0, asyncio.Event(), asyncio.Event()

    async def embed(self, texts, kind):
        self.count += 1
        if self.count == N:
            self.reached.set()
            await self.go.wait()
        return await super().embed(texts, kind)


async def main(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, EmbedderChain([Same(64), Same(128)]), update_distance=0,
                           merge_distance=1e-9) as s:
        for i in range(N):
            await s.remember(f"fact{i} alpha{i} beta{i}")
        new = Pausing(128)
        moving = asyncio.create_task(s.reembed(new, batch=1))
        await new.reached.wait()
        by_model = (await s.stats())["by_model"]
        goes = len((await s.chain.embed_from(["x1"], "document", await s._known_dims()))[0][0])
        hits = await s.recall("fact0 alpha0 beta0", k=N)
        new.go.set()
        await moving
    print("in the file, halfway:", by_model, "| a new memory goes to size", goes)
    print(f"expected: the query goes there too, and finds the memories of that size (8 of {N}), #1 first")
    print("got:      ids", [h.id for h in hits])
    return goes == 128 and [h.id for h in hits][:1] != [1]

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
