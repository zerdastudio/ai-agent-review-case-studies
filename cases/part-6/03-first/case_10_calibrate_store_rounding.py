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


import numpy as np

async def go():
    rng = np.random.default_rng(1)
    async def merger(a, b): return a
    for n in range(400):
        old, new = rng.normal(size=8), rng.normal(size=8)
        table = {"old": old, "new": new, "far 1": -new, "far 2": -new + 0.5 * rng.normal(size=8),
                 "near old": old + 0.01 * rng.normal(size=8)}
        pairs = dict(paraphrases=[("old", "near old")], unrelated=[("old", "new")])
        measured = (await vm.calibrate(Table(table, "m@8"), **pairs)).distances["unrelated"][0][2]
        if measured < 0.1:
            continue
        verdict = await vm.calibrate(Table(table, "m@8"), **pairs, merge_distance=measured)
        if verdict.problems or not verdict.discriminates:
            continue
        async with MemoryStore(os.path.join(TMP, f"{n}.db"), Table(table, "m@8"), update_distance=0.0,
                               merge_distance=1e-12) as s:
            for t in ("old", "far 1", "far 2"):
                await s.remember(t)
            s.merger, s.merge_distance = merger, measured      # the threshold calibrate has just approved
            d = await s.remember("new")
        if d.neighbor_id == 1 and d.op == "merge":
            return n, measured, d
    return None

got = asyncio.run(go())
print("expected: calibrate approves merge_distance = the measured distance of an unrelated pair, so the store adds it")
if got:
    print(f"got:      try {got[0]}: calibrate measured {got[1]!r}, the store {got[2].distance!r} -> {got[2].op}")
else:
    print("got:      no difference found")
finish(got is not None)
