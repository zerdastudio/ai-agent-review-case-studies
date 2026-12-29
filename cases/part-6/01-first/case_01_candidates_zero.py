"""recall(candidates=0) must behave as 'never fewer than k' -> k; it silently becomes the default 3k."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import MemoryStore

VEC = {"q": [1, 0], "a": [1, 0.1], "b": [1, 0.5], "c": [1, 1.0], "d": [1, 2.0]}


class Emb:
    model_id = "fixed@2"
    async def embed(self, texts, kind):
        return [VEC[t] for t in texts]


class Reverse:                      # prefers the farthest candidate it is given, and notes what it was given
    async def rerank(self, query, documents):
        self.seen = list(documents)
        return [float(i) for i in range(len(documents))]


async def go(path):
    out = {}
    async with MemoryStore(path, Emb(), update_distance=0.0001, merge_distance=0.0002) as s:
        for t in "abcd":
            await s.remember(t)
        for c in (-1, 0, 1):
            r = Reverse()
            hits = await s.recall("q", k=1, reranker=r, candidates=c)
            out[c] = (r.seen, hits[0].text)
    return out

tmp = tempfile.mkdtemp()
try:
    out = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
for c, (seen, best) in out.items():
    print(f"k=1 candidates={c}: expected the reranker to see ['a'] and recall to return 'a'; it saw {seen}, returned {best!r}")
sys.exit(1 if out[0] != (["a"], "a") else 0)
