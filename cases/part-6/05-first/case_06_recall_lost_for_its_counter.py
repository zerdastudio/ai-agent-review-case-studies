import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

import sqlite3
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore, StoreClosed


async def main(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, HashingEmbedder(64)) as s:
        await s.remember("invoices paid monthly")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")        # another program is writing: SQLite still lets everybody read
        try:
            print("get and stats read the file meanwhile:", (await s.get(1))["text"], (await s.stats())["active"])
            print("expected: recall returns the memory (it is a read), or raises ValueError/EmbeddingError")
            try:
                hits = await s.recall("invoices")
                print("got:", hits)
                return False
            except (ValueError, EmbeddingError, StoreClosed) as e:
                print("got:", repr(e))
                return False
            except sqlite3.OperationalError as e:
                print("got:", repr(e), "- the hits were found, and lost because their use could not be counted")
                return True
        finally:
            other.rollback()
            other.close()

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
