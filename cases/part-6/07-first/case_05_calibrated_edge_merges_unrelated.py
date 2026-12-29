"""The merge_distance calibrate approves (the closest unrelated pair) makes the store merge that very pair."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import MemoryStore, calibrate

DIMS = 64
async def merger(a, b): return "merged"
class E:
    model_id = f"toy@{DIMS}"
    def __init__(self, table): self.table = table
    async def embed(self, texts, kind): return [self.table[t] for t in texts]

async def main(tmp):
    rng = np.random.default_rng(0)
    for trial in range(60):
        fact = rng.normal(size=DIMS)
        table = {"fact": fact, "same fact": fact + 0.01 * rng.normal(size=DIMS),
                 "other fact": fact + rng.normal(size=DIMS) * 1.0, "merged": fact}
        table |= {f"filler {i}": rng.normal(size=DIMS) for i in range(4)}
        groups = dict(paraphrases=[("fact", "same fact")], unrelated=[("fact", "other fact")])
        edge = (await calibrate(E(table), **groups)).worst("unrelated", min)
        checked = await calibrate(E(table), **groups, merge_distance=edge)
        if checked.problems or not checked.discriminates:
            continue
        async with MemoryStore(os.path.join(tmp, f"{trial}.db"), E(table), update_distance=0.0001,
                               merge_distance=edge, merger=merger) as m:
            for t in ("fact", "filler 0", "filler 1", "filler 2", "filler 3"):
                await m.remember(t)
            d = await m.remember("other fact")
        if d.neighbor_id == 1 and d.op != "add":
            print(f"trial {trial}: calibrate approves merge_distance {edge!r}, no problems")
            print(f"distance of the unrelated pair: calibrate {edge!r}, store {d.distance!r}")
            print("expected: add\ngot     :", d.op, "-> memory 1 is now", repr(d.text))
            return True
    print("the store measured what calibrate measured in every trial")
    return False
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
