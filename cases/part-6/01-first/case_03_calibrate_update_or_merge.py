"""An update threshold that does what the table asks (duplicates update, paraphrases update or merge, unrelated add)."""
import asyncio, math, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import MemoryStore
from vector_memory.calibrate import calibrate


def at(d):                          # a unit vector at cosine distance d from [1, 0]
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]

VEC = {"base": [1.0, 0.0], "dup": at(0.20), "para": at(0.10), "other": at(0.80)}


class Emb:
    model_id = "fixed@2"
    async def embed(self, texts, kind):
        return [VEC[t] for t in texts]


async def go(tmp):
    ops = {}
    async def merger(old, new):
        return "base"
    for t in ("dup", "para", "other"):
        async with MemoryStore(os.path.join(tmp, t + ".db"), Emb(), update_distance=0.3, merge_distance=0.5,
                               merger=merger) as s:
            await s.remember("base")
            ops[t] = (await s.remember(t)).op
    groups = dict(duplicates=[("base", "dup")], paraphrases=[("base", "para")], unrelated=[("base", "other")])
    return ops, await calibrate(Emb(), **groups), await calibrate(Emb(), **groups, update_distance=0.3, merge_distance=0.5)

tmp = tempfile.mkdtemp()
try:
    ops, free, given = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp)
print("the store with update 0.3, merge 0.5:", ops)
print("without thresholds, problems:", free.problems)
print("expected with update 0.3, merge 0.5: no problems (every pair gets the operation the table asks for)")
print("got:", given.problems)
assert ops == {"dup": "update", "para": "update", "other": "add"} and not free.problems
sys.exit(1 if given.problems else 0)
