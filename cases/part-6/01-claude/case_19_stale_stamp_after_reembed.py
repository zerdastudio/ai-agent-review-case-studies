"""A reembed during the rerank: the memory comes back (as it should), stamped with a space it is no longer in."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("Deploys are frozen on Fridays.")

        class During:
            async def rerank(self, query, documents):
                assert await s.reembed(HashingEmbedder(128, name="new")) == 1
                return [1.0] * len(documents)
        [hit] = await s.recall("frozen deploys", reranker=During())
        return hit, await s.get(hit.id), await s.stats()

tmp = tempfile.mkdtemp()
try:
    hit, row, stats = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print(f"spaces in the file: {stats['by_model']}")
print(f"expected model_id in the hit: {row['model_id']!r}; got: {hit.model_id!r}")
sys.exit(1 if hit.model_id != row["model_id"] else 0)
