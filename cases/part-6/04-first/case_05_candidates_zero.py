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

emb = Fixed({"0": [1.0, 0.0], "a": line(.1), "b": line(.2), "c": line(.3)})

class Last:
    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [float(i) for i in range(len(documents))]

async def go():
    out = {}
    async with MemoryStore(f"{tmp}/m.db", emb, update_distance=.001, merge_distance=.002) as s:
        for t in "abc":
            await s.remember(t)
        for c in (-1, 0, 1):
            r = Last()
            [hit] = await s.recall("0", k=1, reranker=r, candidates=c)
            out[c] = (r.seen, hit.text)
    return out

out = asyncio.run(go())
print("k=1; expected: candidates 0 is raised to k like -1 and 1, so the reranker sees 1 text and 'a' comes back")
for c, (seen, text) in out.items():
    print(f"candidates={c}: the reranker saw {seen}, recall returned {text!r}")
finish(tmp, out[0] != out[1])
