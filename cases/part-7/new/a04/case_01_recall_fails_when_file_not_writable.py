import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
import sqlite3
from vector_memory import HashingEmbedder, MemoryStore


async def go(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("deploys are frozen on fridays")
    other = sqlite3.connect(path)
    other.execute("BEGIN IMMEDIATE")          # another program is writing: SQLite still lets everybody read
    try:
        async with MemoryStore(path, HashingEmbedder()) as s:
            print("get() while the file is write-locked:", (await s.get(1))["text"])
            print("expected: recall returns the memory (or raises only ValueError / EmbeddingError)")
            try:
                hits = await s.recall("deploys frozen fridays")
            except sqlite3.OperationalError as e:
                print(f"got: sqlite3.OperationalError: {e}; the hits it had found are lost")
                return 1
            print("got:", [h.text for h in hits])
            return 0
    finally:
        other.rollback()
        other.close()


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
