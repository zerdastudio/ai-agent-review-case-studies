"""calibrate accepts a merge_distance with which the store merges the very pair measured as unrelated."""
import asyncio, logging, math, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(folder):
    import numpy as np
    rng = np.random.default_rng(0)
    merged_wrongly = tried = 0

    async def merger(old, new):
        return "a"
    for n in range(30):
        a = rng.normal(size=256)
        table = {"a": a, "para": a + .1 * rng.normal(size=256), "unrel": a + .8 * rng.normal(size=256)}
        table.update({f"other {i}": rng.normal(size=256) for i in range(3)})
        e = Table(table, "t@256")
        pairs = dict(paraphrases=[("a", "para")], unrelated=[("a", "unrel")])
        edge = (await vm.calibrate(e, **pairs)).worst("unrelated", min)
        if (await vm.calibrate(e, **pairs, merge_distance=edge)).problems:
            continue
        tried += 1
        ops = []
        for others in (0, 3):                 # the same pair, alone in the store or next to three other memories
            async with vm.MemoryStore(os.path.join(folder, f"{n}_{others}.db"), e, update_distance=.001,
                                      merge_distance=edge, merger=merger) as s:
                await s.remember("a")
                for i in range(others):
                    await s.remember(f"other {i}")
                ops.append(await s.remember("unrel"))
        if ops[1].op == "merge":
            if not merged_wrongly:
                print(f"calibrate measured {edge!r} and accepted it as merge_distance (no problems)")
                print(f"store, alone:           {ops[0].op} at {ops[0].distance!r}")
                print(f"store, 3 more memories: {ops[1].op} at {ops[1].distance!r}")
            merged_wrongly += 1
    print(f"expected: 'add' for the unrelated pair in all {tried} models; got 'merge' in {merged_wrongly}")
    return merged_wrongly > 0


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
