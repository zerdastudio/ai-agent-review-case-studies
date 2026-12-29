"""The distance of a pair depends on how many memories are in the store: calibrate approves a threshold that merges two unrelated facts."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


import numpy as np


async def one(path, table, first, threshold):
    async def merger(old, new):
        return "a"
    async with MemoryStore(path, Table(table), update_distance=0.0, merge_distance=threshold, merger=merger) as s:
        for t in first:
            await s.remember(t)
        d = await s.remember("b")
    return d.op, d.distance, d.neighbor_id


async def main(folder):
    for seed in range(400):
        rng = np.random.default_rng(seed)
        a, b, c = (rng.normal(size=8) for _ in range(3))
        c = c - 3 * b                                    # a third fact, far from b
        table = {"a": a.tolist(), "b": b.tolist(), "c": c.tolist(), "p": (a + 0.01).tolist()}
        groups = dict(paraphrases=[("a", "p")], unrelated=[("a", "b")])
        measured = (await vm.calibrate(Table(table), **groups)).worst("unrelated", min)
        approved = await vm.calibrate(Table(table), **groups, merge_distance=measured)
        if approved.problems or not measured < 1.2:
            continue
        alone = await one(os.path.join(folder, f"{seed}a"), table, ["a"], measured)
        more = await one(os.path.join(folder, f"{seed}b"), table, ["a", "c"], measured)
        if alone[0] == "add" and more[0] == "merge" and more[2] == 1:
            print(f"seed {seed}: calibrate measures the unrelated pair a, b at {measured!r}")
            print("and approves merge_distance =", repr(measured), "| problems:", approved.problems)
            print("store with a:       remember(b) ->", alone[:2], "(expected: add)")
            print("store with a and c: expected add, at the same distance")
            print("store with a and c: got", more[:2])
            return True
    print("no pair whose distance depends on the other memories")
    return False


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
