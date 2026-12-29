"""A memory reinforced while the reranker works comes back with a confidence that is no longer in the file."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


async def main():
    class Rerank:
        async def rerank(self, query, documents):
            for _ in range(4):
                await s.remember("the client pays invoices")      # the same fact, told again: update
            return [1.0] * len(documents)

    async with MemoryStore(os.path.join(TMP, "m.db"), HashingEmbedder(), reinforce=0.1) as s:
        await s.remember("the client pays invoices")
        [hit] = await s.recall("client invoices", reranker=Rerank())
        return hit, await s.get(1)

try:
    hit, row = asyncio.run(main())
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("expected: the hit's confidence is the one in the file:", row["confidence"])
print("got     :", hit.confidence)
bad = abs(hit.confidence - row["confidence"]) > 1e-9
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
