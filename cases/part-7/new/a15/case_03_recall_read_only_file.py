"""recall on a file that can only be read raises sqlite3.OperationalError instead of returning the hits."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import sqlite3
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("client pays invoices monthly")
    os.chmod(path, 0o444)
    if os.access(path, os.W_OK):
        print("running as a user that ignores file modes: cannot measure")
        return False
    async with MemoryStore(path, HashingEmbedder()) as s:
        print("the store opens; stats:", await s.stats(), "get:", (await s.get(1))["text"])
        print("expected: recall returns the memory (a read), or raises ValueError / EmbeddingError")
        try:
            hits = await s.recall("client invoices")
        except sqlite3.OperationalError as e:
            print("got: sqlite3.OperationalError:", e)
            return True
        print("got:", hits)
        return False


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
