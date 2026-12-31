import asyncio, os, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "m.db")


class Table:
    """A small embedder: the vectors it is told to give, by text."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


import math


async def go():
    def at(d):
        return [1 - d, math.sqrt(1 - (1 - d) ** 2)]
    t = {"0": [1.0, 0.0], "dup": at(0.2), "para": at(0.1), "far para": at(0.3), "other": at(0.8)}
    groups = dict(duplicates=[("0", "dup")], paraphrases=[("0", "para"), ("0", "far para")],
                  unrelated=[("0", "other")])
    r = await calibrate(Table(t), **groups, update_distance=0.25, merge_distance=0.5)
    ops = {}

    async def merger(old, new):
        return "0"
    for name in ("dup", "para", "far para", "other"):
        async with MemoryStore(os.path.join(tmp, name), Table(t), update_distance=0.25, merge_distance=0.5,
                               merger=merger) as s:
            await s.remember("0")
            ops[name] = (await s.remember(name)).op
    print("what the store does with update 0.25, merge 0.5:", ops)
    print("expected: no problem (duplicate: update; paraphrases: update or merge; unrelated: add)")
    print("got:", r.problems)
    right = ops == {"dup": "update", "para": "update", "far para": "merge", "other": "add"}
    return right and bool(r.problems)


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
