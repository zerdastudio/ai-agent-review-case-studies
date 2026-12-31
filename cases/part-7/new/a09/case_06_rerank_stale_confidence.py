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

# A memory reinforced during the rerank comes back with the confidence it no longer has.
def main(folder):
    async def go():
        async with MemoryStore(os.path.join(folder, "m.db"), Fixed({"base": [1.0, 0.0]}), reinforce=0.25) as s:
            await s.remember("base")
            class R:
                async def rerank(self, query, documents):
                    print("during the rerank:", (await s.remember("base")).op)
                    return [1.0] * len(documents)
            [hit] = await s.recall("base", reranker=R())
            return hit.confidence, (await s.get(1))["confidence"]
    got, stored = asyncio.run(go())
    print(f"expected confidence {stored} (in the file); got {got} in the Hit")
    return got != stored
finish(main)
