import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

async def go(tmp):
    path = os.path.join(tmp, "m.db")
    async with MemoryStore(path, HashingEmbedder(64)) as s:
        await s.remember("deploys are frozen on Fridays")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")          # another program is writing; readers are still welcome
        try:
            print("get, while the other program writes:", (await s.get(1))["text"])
            print("expected: recall returns the memory it found (it is a read)")
            try:
                print("got     :", [h.text for h in await s.recall("deploys Fridays")])
                return False
            except sqlite3.OperationalError as e:
                print(f"got     : sqlite3.OperationalError: {e}")
                return True
        finally:
            other.rollback(); other.close()

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
