"""recall embeds the query for the size a stamp had; a reembed changes that size meanwhile: no memory is found."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


class Provider:
    """The library's HashingEmbedder under one shared stamp; it can be down, or wait before a query."""
    model_id = "model@native"

    def __init__(self, dims):
        self.inner, self.down, self.gate, self.asked = HashingEmbedder(dims), False, None, asyncio.Event()

    async def embed(self, texts, kind):
        if self.down:
            raise ConnectionError("down")
        if kind == "query" and self.gate:
            self.asked.set()
            await self.gate.wait()
        return await self.inner.embed(texts, kind)


async def main(folder):
    primary, backup = Provider(64), Provider(32)
    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([primary, backup])) as store:
        primary.down = True
        await store.remember("The client pays invoices within 30 days.")
        primary.down = False
        query = "client pays invoices"
        before = await store.recall(query)
        backup.gate = asyncio.Event()
        call = asyncio.create_task(store.recall(query))
        await backup.asked.wait()
        moved = await store.reembed(primary)      # starts and ENDS while the query is being embedded
        backup.gate.set()
        during = await call
        after = await store.recall(query)
        print("recall before the reembed:", [h.text for h in before])
        print("reembed finished, memories moved:", moved, "| stats:", await store.stats())
        print("recall after the reembed: ", [h.text for h in after])
        print("expected: the recall that was waiting finds the memory too (already moved, or still to move)")
        print("got:     ", [h.text for h in during])
        return bool(before and after and not during)

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
