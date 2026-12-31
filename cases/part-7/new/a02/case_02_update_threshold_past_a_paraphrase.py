import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
import math
from vector_memory import MemoryStore, calibrate

ANGLE = {}
def pair(name, distance):
    a, b = name + " a", name + " b"
    ANGLE[a], ANGLE[b] = 0.0, math.acos(1 - distance)
    return a, b

class Fixed:
    model_id = "fixed@2"
    async def embed(self, texts, kind):
        return [[math.cos(ANGLE[t]), math.sin(ANGLE[t])] for t in texts]

groups = dict(duplicates=[pair("dup", 0.2)], paraphrases=[pair("near", 0.1), pair("far", 0.3)],
              unrelated=[pair("other", 0.8)])
UPDATE, MERGE = 0.25, 0.5

async def merger(old, new):
    return old

async def op(folder, group, a, b):
    async with MemoryStore(os.path.join(folder, a + ".db"), Fixed(), update_distance=UPDATE, merge_distance=MERGE,
                           merger=merger) as s:
        await s.remember(a)
        return (await s.remember(b)).op

async def go(folder):
    allowed = {"duplicates": {"update"}, "paraphrases": {"merge", "update"}, "unrelated": {"add"}}
    fits = True
    for group, pairs in groups.items():
        for a, b in pairs:
            did = await op(folder, group, a, b)
            print(f"  store, {group}: {did} (README allows {sorted(allowed[group])})")
            fits = fits and did in allowed[group]
    return (fits, (await calibrate(Fixed(), **groups)).problems,
            (await calibrate(Fixed(), **groups, update_distance=UPDATE, merge_distance=MERGE)).problems)

folder = tempfile.mkdtemp()
try:
    fits, without, problems = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print(f"without thresholds, problems: {without}")
print(f"expected: update {UPDATE} / merge {MERGE} give every pair a decision the README allows ({fits}): no problem")
print(f"got:      {problems}")
sys.exit(1 if fits and not without and problems else 0)
