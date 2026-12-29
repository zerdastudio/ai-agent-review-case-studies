import asyncio, logging, os, shutil, sqlite3, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vector_memory
from vector_memory import *
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


# calibrate measures each pair with a 1-row matrix, the store with a row per memory: numpy rounds the two differently.
# So a merge_distance that calibrate approves (the closest unrelated pair, the edge is allowed) merges that very pair.
import numpy as np
from vector_memory.calibrate import calibrate


class Table:
    model_id = "table@256"

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        self.t = {"fact a": rng.normal(size=256) + 0.7, "fact b": rng.normal(size=256) + 0.7}
        self.t["para a"] = self.t["fact a"] + 0.1 * rng.normal(size=256)
        for i in range(7):
            self.t[f"other {i}"] = rng.normal(size=256) - 0.7       # far from both facts

    async def embed(self, texts, kind):
        return [list(self.t[x]) for x in texts]


async def main():
    async def merger(old, new):
        return old

    for seed in range(200):
        e = Table(seed)
        pairs = dict(paraphrases=[("fact a", "para a")], unrelated=[("fact a", "fact b")])
        edge = (await calibrate(e, **pairs)).worst("unrelated", min)
        r = await calibrate(e, **pairs, merge_distance=edge)
        async with MemoryStore(os.path.join(TMP, f"{seed}.db"), e, update_distance=0.001, merge_distance=edge,
                               merger=merger) as s:
            for i in range(7):
                await s.remember(f"other {i}")
            assert (await s.remember("fact a")).op == "add"
            d = await s.remember("fact b")
        if r.problems == [] and r.discriminates and d.op == "merge":
            return seed, edge, r.problems, d
    return None

got = asyncio.run(main())
print("expected: with a merge_distance that calibrate approves, its unrelated pair is added")
if got:
    print(f"got     : seed {got[0]}, merge_distance {got[1]!r}, problems {got[2]}; the store says {got[3].op} "
          f"at distance {got[3].distance!r}")
finish(got is not None)
