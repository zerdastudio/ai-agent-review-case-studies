"""A candidate forgotten during the rerank leaves recall short, while the store still has a memory to give."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

async def main(tmp):
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder()) as m:
        await m.remember("apple pie")
        await m.remember("apple tree in the garden")
        class R:
            async def rerank(self, query, docs):
                if (await m.get(1))["status"] == "active":
                    await m.forget(1)                      # the closest one is forgotten meanwhile
                return [1.0] * len(docs)
        hits = [h.text for h in await m.recall("apple pie", k=1, reranker=R(), candidates=1)]
        best = [h.text for h in await m.recall("apple pie", k=1)]
        print("active memories in the space of the query:", (await m.stats())["by_model"])
    print("expected: the best k=1 the store has:", best)
    print("got     :", hits)
    return len(best) == 1 and hits == []

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
