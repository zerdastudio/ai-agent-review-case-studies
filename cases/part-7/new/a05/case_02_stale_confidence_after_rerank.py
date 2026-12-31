"""recall with a reranker returns the confidence a memory had before it was reinforced."""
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
    async with MemoryStore(path, HashingEmbedder(), reinforce=0.3) as s:
        await s.remember("The client pays invoices within 30 days.", confidence=0.5)
        class Slow:
            async def rerank(self, query, documents):
                await s.remember("The client pays invoices within 30 days.")     # another task, meanwhile
                return [1.0] * len(documents)
        [hit] = await s.recall("client invoices", reranker=Slow())
        row = await s.get(hit.id)
        print("expected: the confidence in the file,", row["confidence"])
        print("got:      Hit.confidence =", hit.confidence)
        return hit.confidence != row["confidence"]

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
