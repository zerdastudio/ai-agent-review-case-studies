import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


import sqlite3
async def go():
    path = os.path.join(TMP, "m.db")
    t = Table({"fact": [1.0, 0.0]})
    async with MemoryStore(path, t) as s:
        await s.remember("fact")
    os.chmod(path, 0o444)
    os.chmod(TMP, 0o555)
    try:
        async with MemoryStore(path, t) as s:
            print("get works:", (await s.get(1))["text"], "| stats works:", await s.stats())
            try:
                return [h.text for h in await s.recall("fact")]
            except sqlite3.Error as e:
                return e
    finally:
        os.chmod(TMP, 0o755)

got = asyncio.run(go())
print("expected: recall returns ['fact'] (or raises ValueError / EmbeddingError, the only errors in the table)")
print("got:     ", repr(got))
finish(isinstance(got, Exception))
