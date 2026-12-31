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


# Two very close texts: calibrate must measure ~0, whatever numpy is told to raise. The store, on its thread, does.
folder = tempfile.mkdtemp()
TABLE = {"a": [1.0, 0.0], "b": [1.0, 1e-25], "far": [0.0, 1.0]}


async def go():
    pairs = dict(paraphrases=[("a", "b")], unrelated=[("a", "far")])
    plain = (await calibrate(Table(TABLE), **pairs)).discriminates
    with np.errstate(all="raise"):
        async with MemoryStore(os.path.join(folder, "m.db"), Table(TABLE)) as s:
            await s.remember("a")
            d = await s.remember("b")
            print("the store, same settings, same vectors:", d.op, d.distance)
        try:
            return plain, (await calibrate(Table(TABLE), **pairs)).discriminates
        except Exception as e:
            return plain, f"{type(e).__name__}: {e}"

plain, got = asyncio.run(go())
finish(folder, f"discriminates = {plain}", got, plain is True and got is not True)
