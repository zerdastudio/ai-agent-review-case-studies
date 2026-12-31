import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
import sqlite3
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


async def go(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, HashingEmbedder(64)) as s:
        await s.remember("The client pays within thirty days")
        other = sqlite3.connect(path, isolation_level=None)
        other.execute("BEGIN IMMEDIATE")       # another program is writing: SQLite still lets everyone read
        try:
            print("  get while the file is locked for writing:", (await s.get(1))["text"])
            try:
                return [h.text for h in await s.recall("client pays")]
            except Exception as e:
                return e
        finally:
            other.execute("ROLLBACK")
            other.close()


folder = tempfile.mkdtemp()
try:
    got = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("expected: the closest memory, or one of the errors promised for recall (ValueError, EmbeddingError)")
print(f"got:      {got!r}")
sys.exit(1 if isinstance(got, Exception) and not isinstance(got, (ValueError, EmbeddingError)) else 0)
