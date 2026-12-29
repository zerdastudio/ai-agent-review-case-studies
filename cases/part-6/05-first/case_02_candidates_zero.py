import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore


class Spy:
    seen = None

    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [float(i) for i in range(len(documents))]      # prefers the farthest it is shown


async def main(folder):
    seen = {}
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(256)) as s:
        for t in ("alpha", "bravo", "carbon", "delta", "echo", "foxtrot", "golf", "hotel"):
            await s.remember(t)
        for c in (1, 0):
            spy = Spy()
            await s.recall("alpha", k=2, reranker=spy, candidates=c)
            seen[c] = spy.seen
    print(f"k=2, candidates=1: the reranker sees {seen[1]} (raised to k)")
    print(f"k=2, candidates=0: expected 2 (raised to k), got {seen[0]} (the default 3k)")
    return seen[0] != 2

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
