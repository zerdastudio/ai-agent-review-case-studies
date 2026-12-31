"""An update threshold above every duplicate and below every unrelated pair fits, when a paraphrase may be an update."""
import asyncio, math, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *

# a pair of texts per distance: the first of each pair is the axis, the second is at that cosine distance from it
GROUPS = {"duplicates": [0.2], "paraphrases": [0.1, 0.3], "unrelated": [0.8]}
PAIRS = {g: [("axis", f"{g} {d}") for d in ds] for g, ds in GROUPS.items()}

class ByDistance:
    model_id = "t@2"
    async def embed(self, texts, kind):
        ds = [0.0 if t == "axis" else float(t.split()[-1]) for t in texts]
        return [[1 - d, math.sqrt(1 - (1 - d) ** 2)] for d in ds]

async def merger(old, new):
    return new

async def go(tmp):
    print("distances:", GROUPS)
    free = await calibrate(ByDistance(), **PAIRS)
    print("without thresholds: problems", free.problems, "suggested update", free.suggested_update)
    result = await calibrate(ByDistance(), **PAIRS, update_distance=0.25, merge_distance=0.5)
    wanted = {"duplicates": {UPDATE}, "paraphrases": {MERGE, UPDATE}, "unrelated": {ADD}}
    fits = True
    for g, pairs in PAIRS.items():
        for i, (a, b) in enumerate(pairs):
            async with MemoryStore(os.path.join(tmp, f"{g}{i}.db"), ByDistance(), update_distance=0.25,
                                   merge_distance=0.5, merger=merger) as s:
                await s.remember(a)
                op = (await s.remember(b)).op
            fits &= op in wanted[g]
            print(f"the store with 0.25 / 0.5: {b!r} -> {op} (README: {' or '.join(sorted(wanted[g]))})")
    print("expected: every pair goes where README's table says, so no problem with 0.25 / 0.5")
    print("got:     ", result.problems)
    return fits and not free.problems and bool(result.problems)

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
