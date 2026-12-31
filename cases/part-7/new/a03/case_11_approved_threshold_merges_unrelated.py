"""A merge threshold approved by calibrate must add the unrelated pair it was checked on, also with other memories."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
import numpy as np
from vector_memory import *

class Table:
    model_id = "t@1536"
    def __init__(self, table): self.table = table
    async def embed(self, texts, kind): return [self.table[t] for t in texts]

async def merger(old, new): return new

async def go(tmp):
    rng = np.random.default_rng(0)
    for n in range(60):
        a = rng.normal(size=1536)
        table = {"fact A": a, "fact B": a + 1.2 * rng.normal(size=1536), "A in other words": a + 0.1 * rng.normal(size=1536)}
        far = [f"far {i}" for i in range(8)]
        table.update({t: rng.normal(size=1536) for t in far})
        e = Table(table)
        pairs = dict(paraphrases=[("fact A", "A in other words")], unrelated=[("fact A", "fact B")])
        edge = (await calibrate(e, **pairs)).worst("unrelated", min)
        if (await calibrate(e, **pairs, merge_distance=edge)).problems:
            continue
        ops = []
        for others in ([], far):
            async with MemoryStore(os.path.join(tmp, f"{n}-{len(others)}.db"), e, update_distance=0.001,
                                   merge_distance=edge, merger=merger) as s:
                for t in others + ["fact A"]:
                    await s.remember(t)
                ops.append(await s.remember("fact B"))
        if ops[0].op == ADD and ops[1].op == MERGE:
            print(f"merge_distance={edge!r}: calibrate finds no problem (the closest unrelated pair is at the edge, which it allows)")
            print("store with fact A only:       expected add, got", ops[0].op, ops[0].distance)
            print("store with 8 other memories:  expected add, got", ops[1].op, ops[1].distance)
            return True
    print("no difference found on this machine")
    return False

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
