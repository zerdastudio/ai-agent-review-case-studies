"""reembed counts as changed, and reports no error for, a memory whose write the file skipped."""
import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


async def main(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, HashingEmbedder(name="old")) as s:
        await s.remember("alpha beta")
        await s.remember("gamma delta")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TRIGGER pinned BEFORE UPDATE ON memories WHEN OLD.id = 1 "
                 "BEGIN SELECT RAISE(IGNORE); END")
    conn.commit()
    conn.close()
    async with MemoryStore(path, HashingEmbedder(name="new")) as s:
        try:
            count = await s.reembed(HashingEmbedder(name="new"))
        except EmbeddingError as e:
            print("got EmbeddingError:", e)
            return False
        spaces = (await s.stats())["by_model"]
    moved = spaces.get("new@256", 0)
    print(f"expected: the count of what changed in the file ({moved}), or an error naming memory 1")
    print(f"got: {count}, no error; spaces in the file: {spaces}")
    return count != moved

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
