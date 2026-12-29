"""recall does not refuse a query vector of the wrong size: every memory of the stamp is hidden."""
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


class OwnChain(EmbedderChain):
    """A chain of the user's own (a cache, a router) that does not look at `known`."""
    async def embed_from(self, texts, kind="document", known=None):
        return await self.embedders[0].embed(texts, kind), self.primary, 0


async def main(folder):
    chain = OwnChain([Table({"base": at(0), "short": [1.0, 0.0, 0.0]})])
    async with MemoryStore(os.path.join(folder, "m.db"), chain) as s:
        await s.remember("base")
        out = {}
        for name, call in (("remember", s.remember), ("recall", s.recall)):
            try:
                out[name] = repr(await call("short"))
            except vm.EmbeddingError as e:
                out[name] = f"EmbeddingError: {e}"
        print("stats:", await s.stats())
    print("a vector of 3 numbers under main@2, whose vectors here have 2")
    print("remember:", out["remember"])
    print("recall:   expected EmbeddingError too, got", out["recall"])
    return out["remember"].startswith("EmbeddingError") and out["recall"] == "[]"


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
