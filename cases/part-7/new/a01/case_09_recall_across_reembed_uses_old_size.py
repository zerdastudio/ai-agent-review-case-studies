"""A recall that crosses a reembed is refused for a size the file no longer has."""
import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder that answers from a table of vectors."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class Changing:
    """The primary: its vectors go from 2 to 3 numbers, and a query can be held back."""
    model_id, size, gate = "small@native", 2, None

    async def embed(self, texts, kind):
        if kind == "query" and self.gate is not None:
            await self.gate.wait()
        return [[1.0] + [0.1] * (self.size - 1) for _ in texts]


async def go(path):
    e = Changing()
    async with MemoryStore(path, e) as s:
        await s.remember("a fact")
        e.gate = asyncio.Event()
        asking = asyncio.create_task(s.recall("a fact"))
        await asyncio.sleep(0.2)               # the recall has read the sizes and waits for its vector
        e.size = 3
        await s.reembed(e)                     # finished: every memory now has 3 numbers
        e.gate.set()
        print("expected: the memory; the query's vector has 3 numbers, like every vector in the file")
        try:
            hits = await asking
            print(f"got:      {hits}")
            failed = not hits
        except Exception as x:
            print(f"got:      {type(x).__name__}: {x}")
            failed = True
        print(f"the same recall asked again: {[h.text for h in await s.recall('a fact')]}")
    return failed


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
