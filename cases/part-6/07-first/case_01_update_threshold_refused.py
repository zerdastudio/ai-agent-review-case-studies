"""A correct update_distance is refused when one paraphrase is closer than a duplicate."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import math
from vector_memory import MemoryStore, calibrate

def at(d):                      # a unit vector at cosine distance d from [1, 0]
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]
V = {"base": [1.0, 0.0], "dup": at(0.12), "para near": at(0.10), "para far": at(0.30), "other": at(0.80)}
class E:
    model_id = "toy@2"
    async def embed(self, texts, kind): return [V[t] for t in texts]
async def merger(a, b): return "para far"

async def main(tmp):
    r = await calibrate(E(), duplicates=[("base", "dup")], paraphrases=[("base", "para near"), ("base", "para far")],
                        unrelated=[("base", "other")], update_distance=0.15, merge_distance=0.5)
    ops = {}
    for i, t in enumerate(["dup", "para near", "para far", "other"]):
        async with MemoryStore(os.path.join(tmp, f"{i}.db"), E(), update_distance=0.15, merge_distance=0.5,
                               merger=merger) as m:
            await m.remember("base"); ops[t] = (await m.remember(t)).op
    print("what the store does with 0.15 / 0.5:", ops)
    fits = ops == {"dup": "update", "para near": "update", "para far": "merge", "other": "add"}
    print("every pair goes where the README table says (paraphrase: merge or update):", fits)
    print("expected: no problems, exit code 0")
    print("got     :", r.problems or "no problems")
    return fits and bool(r.problems)
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
