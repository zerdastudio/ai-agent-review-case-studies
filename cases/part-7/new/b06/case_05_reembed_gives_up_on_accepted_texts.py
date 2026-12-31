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


# reembed with a new size under the same stamp: 9 texts are refused, 3 are not. The 3 must be moved, every time.
import logging, math, random
from vector_memory import EmbeddingError
logging.disable(logging.CRITICAL)
folder = tempfile.mkdtemp()
TEXTS = [f"fact {i}" for i in range(12)]
REFUSED = set(TEXTS[:9])


class Old:
    model_id = "same"
    async def embed(self, texts, kind):
        return [[math.cos(TEXTS.index(t) / 5), math.sin(TEXTS.index(t) / 5), 0.0] for t in texts]


class New:
    model_id = "same"
    async def embed(self, texts, kind):
        if REFUSED & set(texts):
            raise RuntimeError("text refused")
        return [[math.cos(TEXTS.index(t) / 5), math.sin(TEXTS.index(t) / 5)] for t in texts]


async def moved(n):
    path = os.path.join(folder, f"{n}.db")
    async with MemoryStore(path, Old(), update_distance=0.0, merge_distance=1e-6) as s:
        for t in TEXTS:
            assert (await s.remember(t)).op == "add"
        try:
            await s.reembed(New())
        except EmbeddingError as e:
            said = str(e)
        by_size = (await s.stats())["by_model"]
        return by_size.get("same (2 numbers)", 0), said


async def go():
    random.seed(0)     # reembed draws its 8 sample texts with `random`: the same draws at each run of this case
    return [await moved(n) for n in range(60)]

runs = asyncio.run(go())
bad = [said for count, said in runs if count != 3]
if bad:
    print("one of them said:", bad[0][:170])
finish(folder, "the 3 accepted memories moved in 60 runs of 60", f"moved in {60 - len(bad)}, none moved in "
       f"{sum(c == 0 for c, _ in runs)}", bool(bad))
