import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def reproduce(folder):
    path = folder / "memory.db"
    store = MemoryStore(path, HashingEmbedder())
    async with store:
        await store.remember("original fact")

    blocker = sqlite3.connect(path)
    try:
        # Keep the first open in SQLite while close and remember queue behind it.
        blocker.execute("BEGIN EXCLUSIVE")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        close_task = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        writing = asyncio.create_task(store.remember("separate observation"))
        await asyncio.sleep(0)
        assert not any(task.done() for task in (opening, close_task, writing))
        blocker.rollback()
        await asyncio.wait_for(asyncio.gather(opening, close_task), 7)
        try:
            outcome = (await asyncio.wait_for(writing, 7)).op
        except StoreClosed:
            outcome = "StoreClosed"
        with closing(sqlite3.connect(path)) as observer:
            texts = [row[0] for row in observer.execute("SELECT text FROM memories ORDER BY id")]
        return outcome, texts
    finally:
        blocker.close()
        await store.close()


folder = Path(tempfile.mkdtemp())
try:
    outcome, texts = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: StoreClosed for the waiting remember, and ['original fact'] on disk.")
print(f"Got: {outcome}, texts={texts!r}")
sys.exit(1 if outcome == "add" and texts == ["original fact", "separate observation"] else 0)
