import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import sqlite3
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


async def go(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("The client pays invoices within 30 days.")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")      # another program is writing: SQLite still lets everybody read
        try:
            print("reads that work meanwhile:", await s.stats(), (await s.get(1))["text"])
            print("expected: recall returns the memory (or raises ValueError / EmbeddingError)")
            try:
                got, bad = [h.text for h in await s.recall("When does the client pay invoices?")], False
            except (ValueError, EmbeddingError) as e:
                got, bad = repr(e), False
            except sqlite3.OperationalError as e:
                got, bad = repr(e), True
            print(f"got:      {got}")
        finally:
            other.rollback()
            other.close()
    return bad


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
