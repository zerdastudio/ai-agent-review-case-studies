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

# A backup wrote the only memory with 2 numbers. While the primary (3 numbers) embeds a new text, that memory is forgotten.
class Primary:
    model_id = "m"

    async def embed(self, texts, kind):
        self.started.set()
        await self.go_on.wait()
        return [[1.0, 0.0, 0.0] for _ in texts]


async def go():
    path = f"{tmp}/m.db"
    async with MemoryStore(path, Fixed({"old": [1.0, 0.0]}, "m")) as s:
        await s.remember("old")
    primary = Primary()
    primary.started, primary.go_on = asyncio.Event(), asyncio.Event()
    async with MemoryStore(path, primary) as s:
        call = asyncio.create_task(s.remember("new"))
        await primary.started.wait()
        await s.forget(1)
        print("the primary has not answered yet; active memories:", (await s.stats())["active"])
        primary.go_on.set()
        try:
            got = (await call).op
        except EmbeddingError as e:
            got = f"EmbeddingError: {e}"
        active = (await s.stats())["active"]
        again = (await s.remember("new")).op
    print("expected: add (no active memory has 2 numbers any more)")
    print("got:", got, "| active memories:", active)
    print("the same call made again:", again)
    return got.startswith("EmbeddingError") and active == 0 and again == "add"

finish(tmp, asyncio.run(go()))
