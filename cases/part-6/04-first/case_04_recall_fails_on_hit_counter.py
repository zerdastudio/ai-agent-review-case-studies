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

# Another program holds the write lock of the file. Reading is possible (get, stats work), recall is not.
async def go():
    s = MemoryStore(f"{tmp}/m.db", HashingEmbedder())
    await s.remember("deploys are frozen on fridays")
    other = sqlite3.connect(f"{tmp}/m.db", isolation_level=None)
    other.execute("BEGIN IMMEDIATE")
    try:
        print("get while the file is locked for writing:", (await s.get(1))["text"])
        print("expected from recall: the hit, or one of ValueError / EmbeddingError / StoreClosed")
        try:
            hits = await s.recall("deploys frozen")
            print("got:", hits)
            return False
        except (ValueError, EmbeddingError, StoreClosed) as e:
            print("got the promised", repr(e))
            return False
        except sqlite3.OperationalError as e:
            print("got:", repr(e))
            return True
    finally:
        other.execute("ROLLBACK")
        other.close()
        await s.close()

finish(tmp, asyncio.run(go()))
