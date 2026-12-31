"""recall must answer (or raise ValueError/EmbeddingError) while another program is writing the file."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *
import sqlite3, time

async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("client pays invoices monthly")
    other = sqlite3.connect(path, isolation_level=None)
    s = MemoryStore(path, HashingEmbedder())
    try:
        await s.open()
        other.execute("BEGIN IMMEDIATE")      # another program is writing: readers are still allowed
        print("get, stats while another program writes:", (await s.get(1))["text"], await s.stats())
        t = time.time()
        try:
            hits = await s.recall("client pays invoices")
            print("got the hits:", hits)
            return False
        except (ValueError, EmbeddingError) as e:
            print("promised error:", repr(e))
            return False
        except sqlite3.OperationalError as e:
            print("expected: 1 hit, or ValueError / EmbeddingError")
            print(f"got: {e!r} after {time.time() - t:.0f}s: the search had its answer, the `hits` counter failed")
            return True
    finally:
        other.close()
        await s.close()

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
