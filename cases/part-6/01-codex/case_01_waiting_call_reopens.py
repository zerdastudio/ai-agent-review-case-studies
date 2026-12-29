"""A remember waiting for the first open slips past a queued close."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def run(path):
    store = MemoryStore(str(path), HashingEmbedder())
    try:
        # Keep schema creation pending on a real SQLite write reservation.
        with closing(sqlite3.connect(path)) as writer:
            writer.execute("BEGIN IMMEDIATE")
            opening = asyncio.create_task(store.open())
            await asyncio.sleep(0)
            closing_store = asyncio.create_task(store.close())
            await asyncio.sleep(0)
            pending = asyncio.create_task(store.remember("A call waiting for the first open"))
            await asyncio.sleep(0)
            assert all(not task.done() for task in (opening, closing_store, pending))
            writer.rollback()

        await asyncio.gather(opening, closing_store)
        try:
            observed = (await pending).op
        except StoreClosed:
            observed = "StoreClosed"
        count = (await store.stats())["active"]
        print("Expected waiting remember: StoreClosed, active rows after reopening: 0")
        print(f"Got waiting remember: {observed}, active rows after reopening: {count}")
        return observed != "StoreClosed" or count != 0
    finally:
        await store.close()


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(asyncio.wait_for(run(folder / "memory.db"), 10)))
finally:
    shutil.rmtree(folder)
