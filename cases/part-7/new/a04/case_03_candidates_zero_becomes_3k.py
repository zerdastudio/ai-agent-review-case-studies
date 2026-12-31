import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore


async def go(folder):
    seen = {}
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for t in ("alpha", "alpha bravo charlie", "alpha delta echo foxtrot", "golf hotel", "india juliet"):
            await s.remember(t)
        for candidates in (0, 1):
            class Last:                   # prefers the farthest document it is shown
                async def rerank(self, query, documents):
                    seen[candidates] = len(documents)
                    return list(range(len(documents)))
            hits = await s.recall("alpha", k=1, reranker=Last(), candidates=candidates)
            print(f"candidates={candidates}, k=1: the reranker saw {seen[candidates]}, answer {hits[0].text!r}")
    print("expected: 1 document in both calls (candidates raised to k); got:", seen)
    return int(seen[0] != 1)


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
