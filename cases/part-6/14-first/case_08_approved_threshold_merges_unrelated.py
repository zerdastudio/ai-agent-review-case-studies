import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

import numpy as np
class Table:
    model_id = "t@256"
    def __init__(self, t): self.t = t
    async def embed(self, texts, kind): return [self.t[x] for x in texts]

async def go(tmp):
    async def merge(old, new): return old
    rng = np.random.default_rng(0)
    for n in range(60):
        base = rng.normal(size=256)
        t = {"fact A": base, "A again": base + 0.1 * rng.normal(size=256), "fact B": base + 1.5 * rng.normal(size=256)}
        t.update({f"filler {i}": rng.normal(size=256) for i in range(6)})
        e = Table({k: v.tolist() for k, v in t.items()})
        groups = dict(paraphrases=[("fact A", "A again")], unrelated=[("fact A", "fact B")])
        edge = (await calibrate(e, **groups)).worst("unrelated", min)
        if (await calibrate(e, **groups, merge_distance=edge)).problems: continue
        async with MemoryStore(os.path.join(tmp, f"{n}.db"), e, update_distance=0.0, merge_distance=edge, merger=merge) as s:
            for i in range(6): await s.remember(f"filler {i}")
            await s.remember("fact A")
            d = await s.remember("fact B")
        if d.op == "merge":
            print(f"calibrate approves merge_distance={edge!r}: the unrelated pair is at {edge!r}")
            print("expected: add")
            print(f"got     : {d.op}, the store measures {d.distance!r} for the same pair")
            return True
    print("no mismatch in 60 stores"); return False

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
