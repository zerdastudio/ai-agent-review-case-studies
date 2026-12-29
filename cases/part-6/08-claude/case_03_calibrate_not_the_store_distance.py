"""calibrate multiplies one row at a time, the store a whole matrix: a threshold calibrate accepts merges the pair."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

import numpy as np
from vector_memory import MemoryStore, calibrate


class Table:
    model_id = "t"

    def __init__(self, table):
        self.table = table

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def merger(old, new):
    return "merged"


async def go(folder):
    rng = np.random.default_rng(0)
    for n in range(200):
        fact, dup, near = rng.normal(size=16), None, None
        other = fact + rng.normal(size=16)          # the closest unrelated fact, at about 0.3
        table = {"fact": fact, "dup": fact + 0.01 * rng.normal(size=16), "para": fact + 0.2 * rng.normal(size=16),
                 "other": other, "merged": fact}
        fillers = [f"filler {i}" for i in range(4)]
        for f in fillers:
            v = rng.normal(size=16)
            table[f] = v - 3 * fact - 3 * other     # far from both
        e = Table(table)
        groups = dict(duplicates=[("fact", "dup")], paraphrases=[("fact", "para")], unrelated=[("fact", "other")])
        measured = await calibrate(e, **groups)
        update, merge = measured.suggested_update, measured.worst("unrelated", min)
        if update is None or (await calibrate(e, **groups, update_distance=update, merge_distance=merge)).problems:
            continue
        path = os.path.join(folder, f"{n}.db")
        async with MemoryStore(path, e, update_distance=0, merge_distance=1e-9) as s:   # the facts already known
            for f in ["fact"] + fillers:
                await s.remember(f)
        async with MemoryStore(path, e, update_distance=update, merge_distance=merge, merger=merger) as s:
            d = await s.remember("other")
        if d.op != "add":
            print(f"unrelated pair measured by calibrate at {merge!r}; merge_distance={merge!r}: no problems, "
                  f"{(await calibrate(e, **groups, update_distance=update, merge_distance=merge)).report().splitlines()[-1]}")
            print("expected: the store measures the same distance, and adds the unrelated fact")
            print(f"got:      {d.op} into #{d.neighbor_id} at {d.distance!r} (store number {n + 1})")
            return 1
    print("in 200 stores the distances were always the same")
    return 0

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("exit", code)
sys.exit(code)
