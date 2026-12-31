import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Table:
    """A small embedder: a fixed vector for each text; `up = False` makes it fail."""
    def __init__(self, table, model_id):
        self.table, self.model_id, self.up = table, model_id, True

    async def embed(self, texts, kind):
        if not self.up:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def main(go):
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go(path):
    """A memory reinforced (not rewritten) while the reranker works."""
    async with MemoryStore(path, HashingEmbedder(), reinforce=0.4) as s:
        await s.remember("deploys are frozen friday")

        class Rerank:
            async def rerank(self, query, documents):
                assert (await s.remember("deploys are frozen friday")).op == "update"
                return [1.0] * len(documents)

        [hit] = await s.recall("deploys frozen", reranker=Rerank())
        real = (await s.get(1))["confidence"]
    print(f"expected: hit.confidence == {real} (what the file holds when recall re-reads the row)")
    print("got:", hit.confidence)
    return hit.confidence != real

main(go)
