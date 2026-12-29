import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    """An embedder of our own: a table of vectors."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(main):
    tmp = tempfile.mkdtemp()
    try:
        bad = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


import numpy as np


def main(tmp):
    rng = np.random.default_rng(1)
    dims, found = 64, 0

    async def go():
        nonlocal found
        for trial in range(60):
            base = rng.normal(size=dims)
            table = {f"m{i}": rng.normal(size=dims).tolist() for i in range(7)}
            table.update({"new": (base + .3 * rng.normal(size=dims)).tolist(), "old": base.tolist(),
                          "p": base.tolist()})
            e = Table(table, "t@64")
            cal = await vm.calibrate(e, paraphrases=[("p", "old")], unrelated=[("old", "new")])
            edge = cal.worst("unrelated", min)
            ok = await vm.calibrate(e, paraphrases=[("p", "old")], unrelated=[("old", "new")], merge_distance=edge)
            if ok.problems:
                continue

            async def merger(old, new):
                return old
            async with vm.MemoryStore(os.path.join(tmp, f"{trial}.db"), e, update_distance=0, merge_distance=edge,
                                      merger=merger) as s:
                for i in range(7):
                    assert (await s.remember(f"m{i}")).op == "add"
                assert (await s.remember("old")).op == "add"
                d = await s.remember("new")
                if d.op != "add":
                    found += 1
                    if found == 1:
                        print(f"calibrate: unrelated pair at {edge!r}, merge_distance={edge!r} has no problem")
                        print(f"expected: add; got: {d.op} at {d.distance!r}")
    asyncio.run(go())
    print("unrelated facts merged:", found, "of 60")
    return found > 0


finish(main)
