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


import numpy as np


async def go(path):
    """A confidence between 0 and 1 that comes from numpy, the library's own dependency."""
    bad = False
    async with MemoryStore(path, HashingEmbedder()) as s:
        for i, value in enumerate((np.float64(0.5), np.float32(0.5), np.int64(1))):
            try:
                d = await s.remember("memory" + "x" * i, confidence=value)
                print(f"expected: stored; got: {value!r} -> {d.op}")
            except ValueError as e:
                print(f"expected: stored; got: ValueError: {e}")
                bad = True
    return bad

main(go)
