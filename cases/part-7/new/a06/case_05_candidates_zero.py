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
    async with MemoryStore(DB, Table({str(i): at(i / 10) for i in range(10)}), update_distance=0.0001,
                           merge_distance=0.0002) as s:
        for i in range(10):
            await s.remember(str(i))
        seen = []

        class Likes9:
            async def rerank(self, query, documents):
                seen.append(len(documents))
                return [float(d) for d in documents]

        for candidates in (1, 0):
            hits = await s.recall("0", k=2, reranker=Likes9(), candidates=candidates)
            print(f"candidates={candidates}: the reranker saw {seen[-1]}, best hits {[h.text for h in hits]}")
        print("expected: 2 seen with candidates=0 too (below k is raised to k; 3k is for no value given)")
        print("got:", seen[-1])
        return int(seen[-1] != 2)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
