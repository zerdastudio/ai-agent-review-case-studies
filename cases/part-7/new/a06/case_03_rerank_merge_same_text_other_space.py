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
    primary = Table({"base": at(0), "similar": at(0.2)})
    backup = Table({"base": [0.0, 1.0], "similar": [0.0, 1.0]}, "backup@2")

    async def merger(old, new):              # the old text already says it all; meanwhile the primary goes down
        primary.table = {}
        return old

    async with MemoryStore(DB, EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("base")

        class During:
            async def rerank(self, query, documents):
                print("during the rerank:", (await s.remember("similar")).op)
                return [1.0] * len(documents)

        hits = await s.recall("base", reranker=During())
        now = await s.get(1)
        print("in the file now: model_id", now["model_id"])
        print("expected: [] (the merge moved the memory to another space: left out)")
        print("got:", hits)
        return int(any(h.model_id != now["model_id"] for h in hits))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
