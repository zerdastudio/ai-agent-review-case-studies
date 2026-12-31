"""candidates=0 must be raised to k, like candidates=1, not replaced by 3k."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *

async def go(path):
    seen = []
    class Last:
        async def rerank(self, query, documents):
            seen.append(len(documents))
            return [float(i) for i in range(len(documents))]
    async with MemoryStore(path, HashingEmbedder(), update_distance=0.0001, merge_distance=0.0002) as s:
        for t in ("apple", "apple banana", "apple banana cherry", "apple banana cherry grape"):
            await s.remember(t)
        answers = [[h.text for h in await s.recall("apple", k=1, reranker=Last(), candidates=c)] for c in (1, 0)]
    print("k=1, candidates=1: the reranker saw", seen[0], "->", answers[0])
    print("k=1, candidates=0: expected 1 document, the reranker saw", seen[1], "->", answers[1])
    return seen[0] == 1 and seen[1] != 1

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
