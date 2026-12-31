"""A memory reinforced while the reranker works comes back with its old confidence."""
import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder that answers from a table of vectors."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("Deploys are frozen on Fridays", confidence=0.5)

        class Slow:
            async def rerank(self, query, documents):
                d = await s.remember("Deploys are frozen on Fridays")   # the same fact told again meanwhile
                assert d.op == "update", d
                return [1.0] * len(documents)
        [hit] = await s.recall("deploys frozen", reranker=Slow())
        real = (await s.get(hit.id))["confidence"]
    print(f"expected: hit.confidence == {real} (what the file holds when recall reads it again)")
    print(f"got:      hit.confidence == {hit.confidence}")
    return hit.confidence != real


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
