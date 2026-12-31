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
    """A chain of the user's own that does not look at `known`, and whose model now answers with another size."""
    class OwnChain(EmbedderChain):
        async def embed_from(self, texts, kind="document", known=None):
            return await super().embed_from(texts, kind)

    model = Table({"a": [1.0, 0.0, 0.0], "b": [0.0, 1.0, 0.0]}, "small@native")
    async with MemoryStore(path, OwnChain([model])) as s:
        await s.remember("a")
        model.table = {"a": [1.0, 0.0], "b": [0.0, 1.0]}
        try:
            print("remember:", await s.remember("b"))
        except EmbeddingError as e:
            print("remember refuses it: EmbeddingError:", e)
        print("expected: recall refuses the vector too (EmbeddingError)")
        try:
            hits = await s.recall("a")
        except EmbeddingError as e:
            print("got: EmbeddingError:", e)
            return False
        print("got:", hits, " while the store holds", await s.stats())
        return hits == []

main(go)
