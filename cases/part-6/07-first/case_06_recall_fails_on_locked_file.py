"""recall loses its answer, with an sqlite3 error, when it cannot write the use counter."""
import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore

async def main(tmp):
    path = os.path.join(tmp, "m.db")
    async with MemoryStore(path, HashingEmbedder()) as m:
        await m.remember("The client pays invoices within 30 days.")
        other = sqlite3.connect(path, isolation_level=None)
        other.execute("BEGIN IMMEDIATE")          # another program is writing; readers can still read
        try:
            print("get and stats still read:", (await m.get(1))["text"], (await m.stats())["active"])
            print("expected: recall returns the memory (or raises ValueError / EmbeddingError)")
            try:
                print("got     :", await m.recall("client invoices"))
                return False
            except (ValueError, EmbeddingError) as e:
                print("got     :", repr(e)); return False
            except sqlite3.OperationalError as e:
                print("got     :", repr(e)); return True
        finally:
            other.execute("ROLLBACK"); other.close()
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
