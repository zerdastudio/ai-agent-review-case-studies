import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)

import numpy as np
from vector_memory import MemoryStore, calibrate

class Table:
    model_id = "table@64"
    def __init__(self, table): self.table = table
    async def embed(self, texts, kind): return [self.table[t] for t in texts]

async def go(d):
    rng = np.random.default_rng(0)
    for n in range(300):
        a = rng.normal(size=64); b = a + rng.normal(size=64)
        table = {"fact a": a, "fact b": b, "p": a, "p again": a + 0.05 * rng.normal(size=64), "merged": a}
        table.update({f"other {i}": rng.normal(size=64) for i in range(3)})
        table = {t: v.tolist() for t, v in table.items()}
        pairs = dict(paraphrases=[("p", "p again")], unrelated=[("fact a", "fact b")])
        limit = (await calibrate(Table(table), **pairs)).worst("unrelated", min)
        verdict = await calibrate(Table(table), **pairs, merge_distance=limit)
        if verdict.problems:
            continue
        async def merger(old, new): return "merged"
        async with MemoryStore(os.path.join(d, f"{n}.db"), Table(table), update_distance=0.0001,
                               merge_distance=limit, merger=merger) as s:
            for t in ("fact a", "other 0", "other 1", "other 2"):
                assert (await s.remember(t)).op == "add"
            decision = await s.remember("fact b")
            if decision.op != "add":
                return n, limit, verdict.report().splitlines()[-1], decision
    return None

d = tempfile.mkdtemp()
try:
    found = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: with a merge_distance that calibrate approves, the unrelated pair it measured is an 'add' in the store")
if found:
    n, limit, verdict, dec = found
    print(f"got (table {n}): calibrate measures {limit!r}, approves merge_distance={limit!r} ('{verdict}');")
    print(f"     the store measures {dec.distance!r} for the same pair and answers op={dec.op}, text={dec.text!r}")
else:
    print("got: always 'add'")
sys.exit(1 if found else 0)
