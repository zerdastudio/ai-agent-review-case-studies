"""A memory reinforced while the reranker works comes back with a confidence the file no longer has."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        await s.remember("client pays invoices monthly", confidence=0.5)

        class Reranker:
            async def rerank(self, query, documents):
                print("during the rerank:", (await s.remember("client pays invoices monthly")).op)
                return [1.0] * len(documents)

        [hit] = await s.recall("client invoices", reranker=Reranker())
        stored = (await s.get(hit.id))["confidence"]
        print(f"expected hit.confidence {stored} (what the file holds)")
        print(f"got      hit.confidence {hit.confidence}")
        return hit.confidence != stored


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
