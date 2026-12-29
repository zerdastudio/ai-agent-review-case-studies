import asyncio, logging, os, shutil, sqlite3, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vector_memory
from vector_memory import *
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


# Another program has a write transaction open. Reading is allowed by SQLite, and get/stats work; recall raises.
async def main():
    path = os.path.join(TMP, "m.db")
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("the client pays invoices")
        other = sqlite3.connect(path, isolation_level=None)
        other.execute("BEGIN IMMEDIATE")
        try:
            print("stats works:", await s.stats())
            print("get works  :", (await s.get(1))["text"])
            try:
                return await s.recall("client invoices")
            except Exception as e:
                return e
        finally:
            other.execute("ROLLBACK")
            other.close()

got = asyncio.run(main())
print("expected: the hit (or, at worst, one of the promised ValueError / EmbeddingError)")
print("got     :", repr(got))
finish(isinstance(got, sqlite3.Error))
