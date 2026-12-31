"""candidates=0 gives the reranker 3k memories, not k."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate

class Table:
    """A small embedder that answers from a table; with an empty table it is down."""
    def __init__(self, table, model_id):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(distance):
    """A unit vector at this cosine distance from [1, 0]."""
    c = 1.0 - distance
    return [c, (1.0 - c * c) ** 0.5]

async def main(path):
    table = {"q": [1.0, 0.0], "a": at(0.0), "b": at(0.4), "c": at(0.9)}
    async with MemoryStore(path, Table(table, "t@2"), update_distance=0.01, merge_distance=0.02) as s:
        for t in "abc":
            await s.remember(t)
        seen = {}
        for n in (0, 1):
            class Last:
                async def rerank(self, query, documents):
                    seen[n] = list(documents)
                    return [float(i) for i in range(len(documents))]
            [hit] = await s.recall("q", k=1, candidates=n, reranker=Last())
            print(f"candidates={n}: the reranker saw {seen[n]}, the answer is {hit.text!r}")
        print("expected: candidates=0, raised to k=1, shows ['a'] only, like candidates=1")
        print("got:     ", seen[0])
        return len(seen[0]) != 1

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
