import asyncio, atexit, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.dont_write_bytecode = True
from vector_memory import EmbedderChain, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
tmp = tempfile.mkdtemp()
atexit.register(shutil.rmtree, tmp, True)
DB = os.path.join(tmp, "m.db")


class Table:
    """A small offline embedder: fixed vectors by text."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, (1 - (1 - d) ** 2) ** 0.5]


async def main():
    async with MemoryStore(DB, Table({"base": [1.0, 0.0]})) as s:
        await s.remember("base")
        other = sqlite3.connect(DB)          # another program is writing: reads are still allowed
        other.execute("BEGIN IMMEDIATE")
        try:
            print("get() meanwhile reads:", (await s.get(1))["text"])
            print("expected: recall returns the hit 'base' (it may only raise ValueError or EmbeddingError)")
            try:
                hits = await s.recall("base")
            except sqlite3.Error as e:
                print(f"got: no hits, {type(e).__name__}: {e}")
                return 1
            print("got:", [h.text for h in hits])
            return int([h.text for h in hits] != ["base"])
        finally:
            other.rollback()
            other.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
