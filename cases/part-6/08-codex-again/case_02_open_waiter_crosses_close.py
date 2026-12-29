"""A remember already waiting for the first open gets into a later connection."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def run(folder):
    path = folder / "memory.db"
    store = MemoryStore(path, HashingEmbedder())
    # Hold the first real SQLite open in schema setup until both calls are queued.
    blocker = sqlite3.connect(path)
    try:
        blocker.execute("BEGIN EXCLUSIVE")
        blocker.execute("CREATE TABLE unrelated (id INTEGER)")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        close_task = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        pending = asyncio.create_task(store.remember("A request from the old opening"))
        await asyncio.sleep(0)
        blocker.commit()
        await asyncio.wait_for(asyncio.gather(opening, close_task), 7)
        try:
            decision = await asyncio.wait_for(pending, 7)
            result = decision.op
        except StoreClosed:
            result = "StoreClosed"
        with closing(sqlite3.connect(path)) as reader:
            count = reader.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
        print("Expected: StoreClosed and zero memories")
        print(f"Got: {result} and {count} memories")
        return int(result == "add" and count == 1)
    finally:
        blocker.close()
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
