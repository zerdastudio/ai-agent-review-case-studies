import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


import warnings
import numpy as np
warnings.simplefilter("ignore")

async def go():
    t = Table({"a": np.array([1 + 5j, 0.1 + 0j]), "b": np.array([1 - 5j, 0.1 + 0j])}, "broken@2")
    chain = EmbedderChain([t, Table({"a": [1.0, 0.0], "b": [0.0, 1.0]}, "backup@2")])
    async with MemoryStore(os.path.join(TMP, "m.db"), chain) as s:
        return [await s.remember("a"), await s.remember("b")], await s.stats()

got, stats = asyncio.run(go())
print("expected: complex numbers are not a vector of finite floats: the backup answers, two memories")
print("got:     ", [(d.op, d.model_id, d.distance) for d in got], stats)
finish(got[0].model_id == "broken@2")
