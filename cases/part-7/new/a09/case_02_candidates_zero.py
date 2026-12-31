import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
import vector_memory

class Fixed:
    """A small offline embedder: a table from text to vector. An unknown text is a failed call."""
    def __init__(self, table, model_id="primary@2"):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

def finish(main):
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)

# candidates=0 is below k, so k documents should reach the reranker; the default 3k does.
def main(folder):
    vecs = {str(i): at(i / 10) for i in range(10)}
    seen = {}
    async def go():
        async with MemoryStore(os.path.join(folder, "m.db"), Fixed(vecs), update_distance=0.0,
                               merge_distance=0.0001) as s:
            for t in vecs:
                await s.remember(t)
            for c in (1, 0):
                class R:
                    async def rerank(self, query, documents):
                        seen[c] = len(documents)
                        return [float(i) for i in range(len(documents))]
                hits = await s.recall("0", k=2, candidates=c, reranker=R())
                print(f"candidates={c}: reranker saw {seen[c]}, hits {[h.text for h in hits]}")
    asyncio.run(go())
    print("expected: 2 documents for both (raised to k=2); got:", seen)
    return seen[1] == 2 and seen[0] != 2
finish(main)
