"""A duplicate farther than a paraphrase is allowed, but then every update_distance is refused, also the ones that fit."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import math
from vector_memory import MemoryStore, calibrate


class Emb:
    model_id = "angles@2"
    # cosine distance from the first text of each pair
    D = {"dup a": 0, "dup b": .2, "p1 a": 0, "p1 b": .1, "p2 a": 0, "p2 b": .3, "u a": 0, "u b": .8, "merged": 0}

    async def embed(self, texts, kind):
        return [[1 - self.D[t], math.sqrt(1 - (1 - self.D[t]) ** 2)] for t in texts]


def main(folder):
    groups = dict(duplicates=[("dup a", "dup b")], paraphrases=[("p1 a", "p1 b"), ("p2 a", "p2 b")],
                  unrelated=[("u a", "u b")])

    async def merger(old, new):
        return "merged"

    async def go():
        base = await calibrate(Emb(), **groups)
        given = await calibrate(Emb(), **groups, update_distance=0.25, merge_distance=0.5)
        ops = {}
        for a, b in [p for g in groups.values() for p in g]:
            async with MemoryStore(os.path.join(folder, a + ".db"), Emb(), update_distance=0.25, merge_distance=0.5,
                                   merger=merger) as s:
                await s.remember(a)
                ops[b] = (await s.remember(b)).op
        accepted = [u / 100 for u in range(0, 50)
                    if not (await calibrate(Emb(), **groups, update_distance=u / 100, merge_distance=0.5)).problems]
        return base, given, ops, accepted
    base, given, ops, accepted = asyncio.run(go())
    print("without thresholds, problems:", base.problems)
    print("the store with update 0.25, merge 0.5:", ops)
    print("expected: no problem (duplicate -> update, paraphrases -> update or merge, unrelated -> add)")
    print("got problems:", given.problems)
    print("update_distance values from 0.00 to 0.49 that calibrate accepts:", accepted)
    fits = ops == {"dup b": "update", "p1 b": "update", "p2 b": "merge", "u b": "add"}
    return not base.problems and fits and bool(given.problems) and not accepted


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
