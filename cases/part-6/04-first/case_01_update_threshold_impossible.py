import asyncio, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
SRC = str(Path(__file__).resolve().parents[1] / "src")
sys.path.insert(0, SRC)
import logging; logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import *


class Fixed:
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def line(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(tmp, bad):
    shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "OK")
    raise SystemExit(1 if bad else 0)


tmp = tempfile.mkdtemp()

# Duplicate at 0.2, paraphrases at 0.1 and 0.3, unrelated at 0.8: update 0.25 / merge 0.5 does what the README's table asks.
T = {"0": [1.0, 0.0], "dup": line(.2), "para near": line(.1), "para far": line(.3), "unrel": line(.8)}
emb = Fixed(T)
groups = dict(duplicates=[("0", "dup")], paraphrases=[("0", "para near"), ("0", "para far")], unrelated=[("0", "unrel")])

async def merge(old, new):
    return old

async def op(name):
    async with MemoryStore(f"{tmp}/{name}.db", emb, update_distance=.25, merge_distance=.5, merger=merge) as s:
        await s.remember("0")
        return (await s.remember(name)).op

ops = {n: asyncio.run(op(n)) for n in ("dup", "para near", "para far", "unrel")}
print("the store with update=0.25 merge=0.5:", ops)
right = ops == {"dup": "update", "para near": "update", "para far": "merge", "unrel": "add"}
base = asyncio.run(calibrate(emb, **groups))
print("without thresholds, problems:", base.problems)
r = asyncio.run(calibrate(emb, **groups, update_distance=.25, merge_distance=.5))
print("expected with 0.25/0.5: no problems (every pair gets the operation the README asks for)")
print("got:", r.problems)
passing = [u / 100 for u in range(0, 50)
           if not asyncio.run(calibrate(emb, **groups, update_distance=u / 100, merge_distance=.5)).problems]
print("update thresholds from 0.00 to 0.49 that calibrate accepts:", passing)
finish(tmp, right and not base.problems and bool(r.problems) and not passing)
