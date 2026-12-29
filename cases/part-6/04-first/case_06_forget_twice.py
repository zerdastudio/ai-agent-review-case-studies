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

async def go():
    async with MemoryStore(f"{tmp}/m.db", HashingEmbedder()) as s:
        await s.remember("the client pays in 30 days")
        await s.forget(1, "user asked")
        await s.forget(1, "cleanup")
        return await s.history(1), await s.get(1)

h, m = asyncio.run(go())
print("the memory had one text and was forgotten once; expected 1 history entry")
print("got", len(h), [(x["text"], x["reason"]) for x in h], m["status"])
finish(tmp, len(h) != 1)
