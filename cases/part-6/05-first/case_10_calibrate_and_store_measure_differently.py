import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

import numpy as np
from vector_memory import MemoryStore, calibrate


class Fixed:
    model_id = "fixed@256"

    def __init__(self, seed):
        r = np.random.default_rng(seed)
        a = r.normal(size=256)
        self.table = {"fact": a, "same fact": a + 0.3 * r.normal(size=256), "other fact": a + 1.5 * r.normal(size=256)}
        self.table.update({f"filler {i}": r.normal(size=256) for i in range(6)})

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def merger(old, new):
    return "fact"


async def main(folder):
    for seed in range(150):
        e = Fixed(seed)
        pairs = dict(paraphrases=[("fact", "same fact")], unrelated=[("fact", "other fact")])
        edge = (await calibrate(e, **pairs)).worst("unrelated", min)
        result = await calibrate(e, **pairs, merge_distance=edge)
        async with MemoryStore(os.path.join(folder, f"{seed}.db"), e, update_distance=0.01, merge_distance=edge,
                               merger=merger) as s:
            for i in range(6):
                await s.remember(f"filler {i}")
            await s.remember("fact")
            d = await s.remember("other fact")
        if result.problems == [] and d.op != "add":
            print(f"seed {seed}: calibrate with merge_distance={edge!r}: {result.report().splitlines()[-1]}")
            print("expected: the unrelated pair is measured the same by the store, and added")
            print(f"got:      op {d.op}, distance {d.distance!r}")
            return True
    print("no difference found in 150 stores")
    return False

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
