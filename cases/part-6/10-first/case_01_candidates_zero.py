import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore

seen = []
class Rerank:
    async def rerank(self, query, documents):
        seen.append(len(documents))
        return [float(i) for i in range(len(documents))]   # prefers the farthest candidate

async def go(d):
    out = {}
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder(), update_distance=0, merge_distance=0.001) as s:
        for t in ("apple", "apple banana", "apple banana cherry", "apple banana cherry grape"):
            await s.remember(t)
        for c in (1, 0):
            out[c] = [h.text for h in await s.recall("apple", k=1, reranker=Rerank(), candidates=c)]
    return out

d = tempfile.mkdtemp()
try:
    out = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: candidates=1 and candidates=0 are both raised to k=1: the reranker sees 1 document, hit 'apple'")
print(f"got: documents seen {seen}, hits {out}")
sys.exit(1 if seen != [1, 1] else 0)
