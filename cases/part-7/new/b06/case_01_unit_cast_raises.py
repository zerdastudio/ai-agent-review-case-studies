import asyncio, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, MemoryStore
from vector_memory.calibrate import calibrate


class Table:
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(folder, expected, got, defect):
    shutil.rmtree(folder, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "ok")
    raise SystemExit(1 if defect else 0)


# The chain accepts [1, 1e-50]; the store must keep it, "whatever numpy is told to raise".
folder = tempfile.mkdtemp()
VECTOR = {"a fact": [1.0, 1e-50]}


async def remember(name):
    async with MemoryStore(os.path.join(folder, name), Table(VECTOR)) as s:
        return (await s.remember("a fact")).op


async def go():
    plain = await remember("plain.db")
    with np.errstate(all="raise"):
        await EmbedderChain([Table(VECTOR)]).embed(["a fact"])   # accepted here
        try:
            return plain, await remember("raise.db")
        except Exception as e:
            return plain, f"{type(e).__name__}: {e}"

plain, got = asyncio.run(go())
finish(folder, f"{plain} (as with numpy's default settings; the chain accepted the vector)", got,
       plain == "add" and got != "add")
