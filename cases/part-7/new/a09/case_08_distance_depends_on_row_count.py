import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
import vector_memory

class Fixed:
    """A small offline embedder: a table from text to vector. An unknown text is a failed call."""
    def __init__(self, table, model_id="primary@2"):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

def finish(main):
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)

# The same pair of vectors has another distance when the store holds more memories, so a threshold calibrate
# approves merges the unrelated pair it was measured on.
import numpy as np
def main(folder):
    rng = np.random.default_rng(1)
    n, dims = 40, 256
    vecs = {f"m{i}": rng.normal(size=dims).tolist() for i in range(n)}
    e = Fixed(vecs)
    async def one(q):
        async with MemoryStore(os.path.join(folder, q + ".db"), e, update_distance=0.0, merge_distance=1e-9) as s:
            for i in range(n):
                await s.remember(f"m{i}")
            e.table[q] = (np.array(vecs["m7"]) + rng.normal(size=dims)).tolist()
            hit = (await s.recall(q, k=1))[0]
            near = hit.text
            r = await calibrate(e, paraphrases=[(near, near)], unrelated=[(near, q)])
            measured = r.distances["unrelated"][0][2]
            if hit.distance >= measured:
                return False
            r = await calibrate(e, paraphrases=[(near, near)], unrelated=[(near, q)], merge_distance=measured)
            async def merger(old, new):
                e.table["both"] = vecs["m7"]
                return "both"
            s.merge_distance, s.merger = measured, merger
            d = await s.remember(q)
            print(f"calibrate: distance {measured!r}, merge_distance={measured!r} problems: {r.problems}")
            print("expected from the store: add; got:", d.op, "at distance", repr(d.distance))
            return not r.problems and d.op == "merge"
    for i in range(60):
        if asyncio.run(one(f"q{i}")):
            return True
    print("the store and calibrate agree on every pair")
    return False
finish(main)
