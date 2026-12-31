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
    import numpy as np
    v = [3e-30, 4e-30]
    print("in float32 the vector is", np.asarray(v, dtype=np.float32), "- finite, not zero, direction (0.6, 0.8)")
    print("expected: stored, like [3e-20, 4e-20]")
    async with MemoryStore(DB, Table({"tiny": v, "small": [3e-20, 4e-20]})) as s:
        print("[3e-20, 4e-20]:", (await s.remember("small")).op)
        try:
            print("got:", (await s.remember("tiny")).op)
        except Exception as e:
            print(f"got: {type(e).__name__}: {e}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
