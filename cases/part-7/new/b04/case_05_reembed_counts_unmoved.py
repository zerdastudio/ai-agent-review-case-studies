"""reembed counts as changed a memory whose vector was not written, and reports no failure."""
import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


async def go(tmp):
    path = os.path.join(tmp, "m.db")
    async with MemoryStore(path, HashingEmbedder(256, name="old")) as s:
        await s.remember("invoices paid monthly")
        await s.remember("deploys frozen friday")
    conn = sqlite3.connect(path)      # the owner of the file protects one memory
    conn.execute("CREATE TRIGGER keep BEFORE UPDATE ON memories WHEN OLD.id = 1 BEGIN SELECT RAISE(IGNORE); END")
    conn.commit()
    conn.close()
    new = HashingEmbedder(256, name="new")
    async with MemoryStore(path, new) as s:
        try:
            said, error = await s.reembed(new), None
        except EmbeddingError as e:
            said, error = None, e
        spaces = (await s.stats())["by_model"]
    moved = spaces.get("new@256", 0)
    print(f"expected: a count of {moved}, or an EmbeddingError that names memory 1; in the file: {spaces}")
    print(f"got: count {said}, error {error}")
    return error is None and said != moved

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(1 if bad else 0)
