"""A memory reinforced while the reranker works comes back with a confidence that is not in the file."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


class During:
    def __init__(self, action):
        self.action = action

    async def rerank(self, query, documents):
        await self.action()
        return [1.0] * len(documents)


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), Table({"base": at(0), "again": at(0.01)})) as s:
        await s.remember("base")
        [hit] = await s.recall("base", reranker=During(lambda: s.remember("again")))
        row = await s.get(1)
    print("expected the confidence in the file:", row["confidence"])
    print("got", hit.confidence)
    return hit.confidence != row["confidence"]


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
