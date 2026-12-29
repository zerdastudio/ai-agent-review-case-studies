"""candidates=0 is raised to 3k, not to k."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore

async def main(tmp):
    seen = []
    class R:
        async def rerank(self, query, docs):
            seen.append(len(docs)); return [float(i) for i in range(len(docs))]
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder()) as m:
        for t in ("apple pie", "apple tree garden", "apple juice glass bottle", "apple computer desk lamp chair"):
            await m.remember(t)
        plain = [h.text for h in await m.recall("apple pie", k=1)]
        one = [h.text for h in await m.recall("apple pie", k=1, reranker=R(), candidates=1)]
        zero = [h.text for h in await m.recall("apple pie", k=1, reranker=R(), candidates=0)]
    print("closest memory:", plain)
    print("candidates=1:", seen[0], "document(s) reranked ->", one)
    print("candidates=0: expected 1 document (never fewer than k=1) ->", one)
    print("candidates=0: got", seen[1], "documents ->", zero)
    return seen[1] != 1
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
