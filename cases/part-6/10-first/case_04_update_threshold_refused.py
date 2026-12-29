import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)

import math
from vector_memory import MemoryStore, calibrate

table = {}
def pair(name, distance):          # two unit vectors at this cosine distance
    c = 1 - distance
    table[name + " a"], table[name + " b"] = [1.0, 0.0], [c, math.sqrt(1 - c * c)]
    return name + " a", name + " b"
class Table:
    model_id = "table@2"
    async def embed(self, texts, kind): return [table[t] for t in texts]

groups = dict(duplicates=[pair("dup", 0.2)], paraphrases=[pair("near", 0.1), pair("far", 0.3)],
              unrelated=[pair("unrelated", 0.8)])
table["merged"] = [1.0, 0.0]
UPDATE, MERGE = 0.25, 0.5

async def go(d):
    ops = {}
    async def merger(old, new): return "merged"
    for g, pairs in groups.items():
        for a, b in pairs:
            async with MemoryStore(os.path.join(d, a + ".db"), Table(), update_distance=UPDATE, merge_distance=MERGE,
                                   merger=merger) as s:
                await s.remember(a)
                ops.setdefault(g, []).append((await s.remember(b)).op)
    plain = await calibrate(Table(), **groups)
    given = await calibrate(Table(), **groups, update_distance=UPDATE, merge_distance=MERGE)
    any_ok = [u / 1000 for u in range(500)
              if not (await calibrate(Table(), **groups, update_distance=u / 1000, merge_distance=MERGE)).problems]
    return ops, plain, given, any_ok

d = tempfile.mkdtemp()
try:
    ops, plain, given, any_ok = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
right = ops == {"duplicates": ["update"], "paraphrases": ["update", "merge"], "unrelated": ["add"]}
print(f"the store with update={UPDATE}, merge={MERGE} answers {ops}: what the README table asks: {right}")
print(f"calibrate without thresholds: problems={plain.problems}")
print("expected: no problem with these thresholds either")
print(f"got: problems={given.problems}; update thresholds from 0 to 0.499 it accepts: {any_ok}")
sys.exit(1 if right and not plain.problems and given.problems else 0)
