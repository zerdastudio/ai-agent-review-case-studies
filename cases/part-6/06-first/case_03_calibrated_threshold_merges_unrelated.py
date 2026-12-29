"""calibrate's distance is not the store's: an approved merge_distance merges the unrelated pair."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import math
import numpy as np
from vector_memory import *


class Table:
    """A small offline embedder: text -> vector."""
    def __init__(self, table, model_id): self.table, self.model_id = table, model_id
    async def embed(self, texts, kind): return [list(self.table[t]) for t in texts]


def at(d):   # a unit vector at cosine distance d from [1, 0]
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


async def merger(a, b): return a


async def go(d):
    rng, bad = np.random.default_rng(0), 0
    for trial in range(40):
        t = {f"m{i}": (rng.normal(size=256) + 1).tolist() for i in range(6)}
        t["new"] = (rng.normal(size=256) + 1).tolist()
        t["para"] = (np.array(t["new"]) + .01).tolist()
        e = Table(t, "t@256")
        unrelated = [(f"m{i}", "new") for i in range(6)]
        first = await calibrate(e, paraphrases=[("new", "para")], unrelated=unrelated)
        low = first.worst("unrelated", min)
        r = await calibrate(e, paraphrases=[("new", "para")], unrelated=unrelated, merge_distance=low)
        assert r.problems == [] and r.discriminates
        # the six facts are written with thresholds that add them all, then the approved one is used
        path = os.path.join(d, f"{trial}.db")
        async with MemoryStore(path, e, update_distance=0, merge_distance=1e-6) as s:
            for i in range(6): await s.remember(f"m{i}")
        async with MemoryStore(path, e, update_distance=0, merge_distance=low, merger=merger) as s:
            x = await s.remember("new")
        if x.op != "add":
            bad += 1
            if bad == 1:
                print(f"calibrate: closest unrelated {low!r}, merge_distance={low!r} approved, no problems")
                print(f"expected: add\ngot:      {x.op}, distance {x.distance!r}")
    print(f"{bad} of 40 stores merged an unrelated fact under a threshold calibrate approved")
    return 1 if bad else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
