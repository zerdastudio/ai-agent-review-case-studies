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
        await s.forget(1, "user asked")
        await s.forget(1, "cleanup")
        got = [(h["text"], h["reason"]) for h in await s.history(1)]
        print("expected: the one text the memory had, once: [('base', 'user asked')]")
        print("got:", got)
        return int(len(got) != 1)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
