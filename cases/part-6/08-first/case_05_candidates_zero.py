import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore


class Spy:
    seen = 0

    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [float(i) for i in range(len(documents))]   # likes the farthest one best


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for t in ("alpha beta", "alpha gamma delta", "zeta eta theta", "iota kappa", "lambda omicron", "sigma tau"):
            await s.remember(t)
        got = {}
        for c in (1, 0):
            spy = Spy()
            hits = await s.recall("alpha beta", k=1, reranker=spy, candidates=c)
            got[c] = spy.seen
            print(f"k=1, candidates={c}: expected 1 document reranked, got {spy.seen}; answer {hits[0].text!r}")
        return 1 if got[1] == 1 and got[0] != 1 else 0

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
sys.exit(code)
