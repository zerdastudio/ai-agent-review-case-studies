"""In a chain with a fallback, a query during a reembed of the same store does not go where most memories are."""
import asyncio, os, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Sized(HashingEmbedder):
    """The stamp says "native": two endpoints under one name give two sizes."""
    def __init__(self, dims):
        super().__init__(dims)
        self.model_id = "small@native"


class Pausing(Sized):
    def __init__(self, dims, at):
        super().__init__(dims)
        self.at, self.reached, self.go_on = at, asyncio.Event(), asyncio.Event()

    async def embed(self, texts, kind):
        self.at -= 1
        if self.at == 0:
            self.reached.set()
            await self.go_on.wait()
        return await super().embed(texts, kind)


async def go(tmp):
    path = os.path.join(tmp, "m.db")
    facts = ["invoices paid monthly", "deploys frozen friday", "staging reset monday", "metric units preferred",
             "client lives abroad"]
    async with MemoryStore(path, Sized(256), update_distance=0.0, merge_distance=0.01) as s:
        for f in facts:
            await s.remember(f)
        s.chain = EmbedderChain([Sized(256), Sized(512)])
        new = Pausing(512, at=6)          # 1 call for the size, then one per memory: it stops with 4 of 5 moved
        moving = asyncio.create_task(s.reembed(new, batch=1))
        await new.reached.wait()
        async with MemoryStore(path, EmbedderChain([Sized(256), Sized(512)])) as other:
            theirs = len(await other.recall(facts[0], k=9))
        hits = await s.recall(facts[0], k=9)
        new.go_on.set()
        await moving
    print("expected: 4 of 5 memories have the new size, so the query goes to the embedder of that size and finds 4, "
          f"{facts[0]!r} first (another store with the same chain on this file finds {theirs})")
    print(f"got: {len(hits)} hit(s): {[(h.text, round(h.distance, 3)) for h in hits]}")
    return len(hits) != 4

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(1 if bad else 0)
