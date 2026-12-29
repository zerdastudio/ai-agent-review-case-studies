import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore


class During:
    """A reranker during whose work something else happens in the store."""
    def __init__(self, action):
        self.action = action

    async def rerank(self, query, documents):
        await self.action()
        return [1.0] * len(documents)


async def main(folder):
    bad = 0
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64), reinforce=0.3) as s:
        await s.remember("invoices paid monthly", confidence=0.5)
        [hit] = await s.recall("invoices", reranker=During(lambda: s.remember("invoices paid monthly")))
        now = await s.get(1)
        print(f"reinforced meanwhile: expected confidence {now['confidence']} (the file), got {hit.confidence}")
        bad += hit.confidence != now["confidence"]
        [hit] = await s.recall("invoices", reranker=During(lambda: s.reembed(HashingEmbedder(32, name="new"))))
        now = await s.get(1)
        print(f"re-embedded meanwhile: expected model_id {now['model_id']} (the file), got {hit.model_id}")
    return bad

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
