"""calibrate refuses an update_distance that fits, because a paraphrase is nearer than a duplicate."""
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


t = {"o": [1, 0], "dup": at(.2), "p1": at(.1), "p2": at(.3), "u": at(.8)}
r = asyncio.run(calibrate(Table(t, "t@2"), duplicates=[("o", "dup")], paraphrases=[("o", "p1"), ("o", "p2")],
                          unrelated=[("o", "u")], update_distance=.25, merge_distance=.5))
print("duplicate 0.2 (update), paraphrases 0.1 (update) and 0.3 (merge), unrelated 0.8 (add); thresholds 0.25 / 0.5")


async def ops():
    out, d = {}, tempfile.mkdtemp()
    async def merger(a, b): return "o"
    try:
        for x in ("dup", "p1", "p2", "u"):
            async with MemoryStore(os.path.join(d, x), Table(t, "t@2"), update_distance=.25, merge_distance=.5,
                                   merger=merger) as s:
                await s.remember("o")
                out[x] = (await s.remember(x)).op
    finally:
        shutil.rmtree(d)
    return out
got = asyncio.run(ops())
print("the store with these thresholds:", got)
fits = got == {"dup": "update", "p1": "update", "p2": "merge", "u": "add"}
print("expected: no problems\ngot:     ", r.problems)
sys.exit(1 if fits and r.problems else 0)
