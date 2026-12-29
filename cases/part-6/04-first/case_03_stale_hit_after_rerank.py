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

emb = Fixed({"0": [1.0, 0.0], "same": line(.01), "similar": line(.2)})

class During:
    def __init__(self, act):
        self.act = act
    async def rerank(self, query, documents):
        await self.act()
        return [1.0] * len(documents)

async def reinforced():
    async with MemoryStore(f"{tmp}/a.db", emb) as s:
        await s.remember("0")
        [hit] = await s.recall("0", reranker=During(lambda: s.remember("same")))
        return hit.confidence, (await s.get(1))["confidence"]

async def moved():
    primary, backup = Fixed(dict(emb.table)), Fixed(emb.table, "backup@2")
    async def merge(old, new):       # the old text already says it all, and the primary goes down
        primary.table = {}
        return old
    async with MemoryStore(f"{tmp}/b.db", EmbedderChain([primary, backup]), merger=merge) as s:
        await s.remember("0")
        hits = await s.recall("0", reranker=During(lambda: s.remember("similar")))
        return [h.model_id for h in hits], (await s.get(1))["model_id"]

got, infile = asyncio.run(reinforced())
print(f"reinforced during the rerank: expected confidence {infile} (in the file), got {got}")
models, now = asyncio.run(moved())
print(f"merged into {now} during the rerank: expected no hit, got hits stamped {models}")
finish(tmp, got != infile or (now == "backup@2" and bool(models)))
