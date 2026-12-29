"""The same two texts have one distance in `calibrate` and another in a store with more memories, so a merge threshold
that `calibrate` approves merges the very pair it was measured on. (float32 rounding of the BLAS: needs numpy's own
kernels to differ between one row and many, so the script searches some seeds and prints the ones that do.)"""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import MemoryStore
from vector_memory.calibrate import calibrate


class Emb:
    model_id = "fixed@1536"
    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        base = rng.normal(size=1536)
        self.v = {"fact": base, "same fact": base + 0.3 * rng.normal(size=1536), "other": base + rng.normal(size=1536)}
        self.v.update({f"filler {i}": rng.normal(size=1536) for i in range(8)})
    async def embed(self, texts, kind):
        return [self.v[t].tolist() for t in texts]


async def merger(old, new):
    return "fact"


async def op(path, emb, threshold, fillers):
    async with MemoryStore(path, emb, update_distance=0.001, merge_distance=threshold, merger=merger) as s:
        await s.remember("fact")
        for i in range(fillers):
            await s.remember(f"filler {i}")
        d = await s.remember("other")
        return d.op, d.neighbor_id, d.distance


async def go(tmp):
    found = 0
    for seed in range(40):
        emb = Emb(seed)
        pairs = dict(paraphrases=[("fact", "same fact")], unrelated=[("fact", "other")])
        limit = (await calibrate(emb, **pairs)).worst("unrelated", min)
        approved = await calibrate(emb, **pairs, merge_distance=limit)
        assert not approved.problems and approved.discriminates
        alone = await op(os.path.join(tmp, f"{seed}a.db"), emb, limit, 0)
        many = await op(os.path.join(tmp, f"{seed}b.db"), emb, limit, 8)
        if many[0] == "merge":
            found += 1
            if found == 1:
                print(f"seed {seed}: calibrate approves merge_distance={limit!r} (no problems) for this unrelated pair")
                print("  store with 1 memory:   expected add, got", alone)
                print("  store with 9 memories: expected add, got", many)
    print(f"{found} of 40 seeds merge the unrelated pair")
    return found

tmp = tempfile.mkdtemp()
try:
    found = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp)
sys.exit(1 if found else 0)
