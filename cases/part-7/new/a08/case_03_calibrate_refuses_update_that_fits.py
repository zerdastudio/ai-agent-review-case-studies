import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import MemoryStore, calibrate

class Table:
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(distance):
    c = 1.0 - distance
    return [c, (1.0 - c * c) ** 0.5]


async def go(folder):
    # duplicate 0.2, paraphrases 0.1 and 0.3, unrelated 0.8; thresholds: update below 0.25, merge below 0.5
    e = Table({"0": [1.0, 0.0], "dup": at(0.2), "p1": at(0.1), "p2": at(0.3), "u": at(0.8), "merged": [1.0, 0.0]})

    async def merger(old, new):
        return "merged"

    ops = {}
    for t in ("dup", "p1", "p2", "u"):
        async with MemoryStore(os.path.join(folder, t + ".db"), e, update_distance=0.25, merge_distance=0.5,
                               merger=merger) as s:
            await s.remember("0")
            ops[t] = (await s.remember(t)).op
    allowed = {"dup": {"update"}, "p1": {"update", "merge"}, "p2": {"update", "merge"}, "u": {"add"}}
    fits = all(ops[t] in allowed[t] for t in ops)
    result = await calibrate(e, duplicates=[("0", "dup")], paraphrases=[("0", "p1"), ("0", "p2")],
                             unrelated=[("0", "u")], update_distance=0.25, merge_distance=0.5)
    print(f"the real store with 0.25 / 0.5 decides {ops}: as README's table wants: {fits}")
    print("expected: no problem reported for update_distance=0.25, merge_distance=0.5")
    print(f"got:      {result.problems}; {result.report().splitlines()[-1]}")
    return fits and bool(result.problems)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
