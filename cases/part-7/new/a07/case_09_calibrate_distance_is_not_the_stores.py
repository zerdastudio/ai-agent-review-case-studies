import asyncio, os, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "m.db")


import numpy as np


class Dense:
    """A deterministic embedder with vectors of a real model's size. The "far" texts have nothing in common."""
    model_id = "dense@384"

    async def embed(self, texts, kind):
        out = []
        for t in texts:
            kind, n = t.split()
            own = np.random.default_rng((1000 if kind == "far" else 100) + int(n)).normal(size=384)
            base = 0 if kind == "far" else np.random.default_rng(1).normal(size=384)
            out.append((base + 0.9 * own).tolist())
        return out


async def go():
    async def merger(old, new):
        return old
    e = Dense()
    wrong = []
    for n in range(1, 101):
        groups = dict(paraphrases=[("fact 0", "fact 0")], unrelated=[("fact 0", f"fact {n}")])
        edge = (await calibrate(e, **groups)).worst("unrelated", min)
        if (await calibrate(e, **groups, merge_distance=edge)).problems:
            continue                                # only thresholds that calibrate approves
        async with MemoryStore(os.path.join(tmp, f"{n}.db"), e, update_distance=1e-3, merge_distance=edge,
                               merger=merger) as s:
            for text in ("fact 0", "far 1", "far 2", "far 3", "far 4"):     # the store holds other memories too
                assert (await s.remember(text)).op == "add"
            d = await s.remember(f"fact {n}")
        if d.op != "add":
            wrong.append((f"fact {n}", d.op, d.distance, edge))
    print("expected: with a merge_distance that calibrate approved for it, an unrelated pair is always an add")
    print(f"got: {len(wrong)} of 100 are not; the first (text, op, distance in the store, distance measured = "
          f"merge_distance):\n  {wrong[:1]}")
    return bool(wrong)


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
