"""calibrate accepts a merge threshold with which the store merges the very pair measured as unrelated."""
import asyncio, logging, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
from vector_memory import MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Dense:
    """Dense vectors, as real models give: a text is its topic's direction plus some of its own."""
    model_id = "dense@256"

    async def embed(self, texts, kind):
        def direction(name):
            return np.random.default_rng(list(name.encode())).normal(size=256)
        return [(direction(t.split()[0]) + 0.5 * direction(t)).tolist() for t in texts]


async def merger(old, new):
    return old + "; " + new


async def go(folder):
    e, para = Dense(), [("same text", "same text ")]
    for n in range(60):
        a, b = f"topic{n} one", f"topic{n} two"
        first = await calibrate(e, paraphrases=para, unrelated=[(a, b)])
        limit = first.distances["unrelated"][0][2]
        if not 0.01 < limit < 0.95:
            continue
        verdict = await calibrate(e, paraphrases=para, unrelated=[(a, b)], merge_distance=limit)
        if verdict.problems:
            continue
        for others in (0, 1, 3, 7):
            async with MemoryStore(os.path.join(folder, f"{n}_{others}.db"), e, update_distance=0.0,
                                   merge_distance=limit, merger=merger) as s:
                await s.remember(a)
                for i in range(others):
                    await s.remember(f"filler{i} thing{i} stuff{i}")
                d = await s.remember(b)
            if d.op != "add":
                print(f"calibrate: unrelated pair at {limit!r}, merge_distance={limit!r}: problems {verdict.problems}, "
                      f"{verdict.report().splitlines()[-1]!r}")
                print("expected: add (the pair is unrelated, and its measured distance is not below the threshold)")
                print(f"got:      {d.op} at distance {d.distance!r}, with {others + 1} memories in the store")
                return True
    print("every accepted threshold kept the unrelated pair apart")
    return False


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
