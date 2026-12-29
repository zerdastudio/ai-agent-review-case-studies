"""A memory reinforced while the reranker works comes back with the confidence it had before."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore

FACT = "The client pays invoices within 30 days."


async def go(path):
    async with MemoryStore(path, HashingEmbedder(), reinforce=0.4) as s:
        await s.remember(FACT)

        class During:
            async def rerank(self, query, documents):
                self.decision = await s.remember(FACT)
                return [1.0] * len(documents)
        r = During()
        [hit] = await s.recall("client invoices", reranker=r)
        return r.decision.op, hit.confidence, (await s.get(1))["confidence"]

tmp = tempfile.mkdtemp()
try:
    op, got, stored = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print(f"during the rerank: {op}; confidence in the file (expected in the hit): {stored}; confidence in the hit: {got}")
sys.exit(1 if got != stored else 0)
