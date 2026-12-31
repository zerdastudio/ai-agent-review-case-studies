"""calibrate approves a merge threshold with which the store merges the very pair measured as unrelated."""
import asyncio, os, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import numpy as np
from vector_memory import MemoryStore
from vector_memory.calibrate import calibrate


class Table:
    model_id = "t@8"
    def __init__(self, table): self.table = table
    async def embed(self, texts, kind): return [self.table[t] for t in texts]


async def attempt(path, seed):
    rng = np.random.default_rng(seed)
    a = rng.normal(size=8)
    table = {"a": a, "same as a": a + 0.01 * rng.normal(size=8), "b": a + 0.8 * rng.normal(size=8)}
    others = [f"other {i}" for i in range(4)]
    table.update({t: -a + 0.5 * rng.normal(size=8) for t in others})   # far from both
    e = Table({t: v.tolist() for t, v in table.items()})
    pairs = dict(paraphrases=[("a", "same as a")], unrelated=[("a", "b")])
    limit = (await calibrate(e, **pairs)).worst("unrelated", min)
    checked = await calibrate(e, **pairs, merge_distance=limit)
    if checked.problems or not checked.discriminates:
        return None
    async def merger(old, new): return "a"
    async with MemoryStore(path, e, update_distance=0.0, merge_distance=limit, merger=merger) as s:
        for t in ["a", *others]:
            await s._db(s._insert, t, e.model_id, np.float32(table[t] / np.linalg.norm(table[t])), 0.5)
        return limit, await s.remember("b")

tmp, bad, tried = tempfile.mkdtemp(), [], 0
try:
    for seed in range(150):
        r = asyncio.run(attempt(os.path.join(tmp, f"{seed}.db"), seed))
        if r is not None:
            tried += 1
            if r[1].op != "add":
                bad.append((seed, r))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"expected: {tried} approved thresholds, and the unrelated pair is added with each")
print(f"got:      {len(bad)} not added")
for seed, (limit, d) in bad[:1]:
    print(f"  seed {seed}: approved merge_distance {limit!r}, the store measured {d.distance!r}: {d.op}")
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
