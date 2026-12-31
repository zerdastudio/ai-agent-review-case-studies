"""Forgetting a forgotten memory writes its one text into the history again."""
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


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        d = await s.remember("The client pays within 30 days")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id, "cleanup job")
        rows = [(h["text"], h["reason"]) for h in await s.history(d.memory_id)]
    print("expected: 1 entry, the memory had one text and was forgotten once")
    print(f"got:      {len(rows)} entries: {rows}")
    return len(rows) != 1


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
