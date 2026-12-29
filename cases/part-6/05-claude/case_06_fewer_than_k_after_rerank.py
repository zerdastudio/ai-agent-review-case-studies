import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore


class During:
    def __init__(self, action):
        self.action = action

    async def rerank(self, query, documents):
        await self.action()
        return [1.0] * len(documents)


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(256)) as s:
        for t in ("invoices paid monthly", "invoices sent friday", "invoices archived yearly"):
            await s.remember(t)
        hits = await s.recall("invoices paid monthly", k=2, candidates=2, reranker=During(lambda: s.forget(1)))
        active = (await s.stats())["active"]
    print(f"k=2, one candidate forgotten during the rerank, {active} memories still active")
    print(f"expected: 2 hits (the best k it has), got {len(hits)}: {[h.text for h in hits]}")
    return len(hits) < min(2, active)

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
