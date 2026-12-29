"""recall on a file that cannot be written: the answer is found, then lost because the use counter cannot be saved."""
import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("The client pays invoices within 30 days.")
    other = sqlite3.connect(path)          # another program in the middle of a write: "not now"
    other.execute("BEGIN IMMEDIATE")
    try:
        async with MemoryStore(path, HashingEmbedder()) as s:
            print("opened; get(1) ->", (await s.get(1))["text"], "| stats ->", (await s.stats())["active"])
            try:
                hits = await s.recall("When does the client pay invoices?")
                return [h.text for h in hits]
            except sqlite3.OperationalError as e:
                return e
    finally:
        other.rollback()
        other.close()

tmp = tempfile.mkdtemp()
try:
    got = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print("expected from recall: the memory (or one of the errors promised: ValueError, EmbeddingError)")
print("got:", repr(got))
sys.exit(1 if isinstance(got, Exception) else 0)
