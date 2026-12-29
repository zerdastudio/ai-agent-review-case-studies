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

# The same pair, the threshold calibrate accepts, and a store with or without other (far away) memories in it.
import numpy as np
rng = np.random.default_rng(1)
N = 200
base = rng.normal(size=(N, 256))
T = {f"o{i}": base[i].tolist() for i in range(N)}
T.update({f"n{i}": (base[i] + .7 * rng.normal(size=256)).tolist() for i in range(N)})
emb = Fixed(T, "t@256")

async def merge(old, new):
    return old

async def op(path, texts, new, threshold):
    async with MemoryStore(path, emb, update_distance=.01, merge_distance=threshold, merger=merge) as s:
        for t in texts:
            await s.remember(t)
        d = await s.remember(new)
        return d.op, d.distance, d.neighbor_id

bad = 0
for i in range(60):
    pair = (f"o{i}", f"n{i}")
    thr = asyncio.run(calibrate(emb, paraphrases=[("o0", "o0")], unrelated=[pair])).worst("unrelated", min)
    verdict = asyncio.run(calibrate(emb, paraphrases=[("o0", "o0")], unrelated=[pair], merge_distance=thr)).problems
    alone = asyncio.run(op(f"{tmp}/a{i}.db", [pair[0]], pair[1], thr))
    crowd = asyncio.run(op(f"{tmp}/b{i}.db", [pair[0]] + [f"o{j}" for j in range(100, 102)], pair[1], thr))
    if not verdict and alone[0] == "add" and crowd[0] == "merge" and crowd[2] == 1:
        bad += 1
        if bad <= 3: print(f"pair {i}: calibrate accepts merge_distance={thr!r}; expected add in both stores")
        if bad <= 3: print(f"   alone: {alone[:2]}; with 2 other memories: {crowd[:2]}")
print("pairs whose decision changes:", bad, "of 60")
finish(tmp, bad > 0)
