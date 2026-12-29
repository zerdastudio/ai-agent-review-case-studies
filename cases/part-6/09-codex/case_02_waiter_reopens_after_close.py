"""A remember waiting for the initial open survives a close queued ahead of it."""
import asyncio
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def reproduce(folder):
    db = str(folder / "memory.db")
    store = MemoryStore(db, HashingEmbedder())
    await store.open()
    await store.close()

    blocker = sqlite3.connect(db)
    try:
        # Keep the new connection from reading the schema until all three calls are queued.
        blocker.execute("BEGIN EXCLUSIVE")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        closing = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        waiting = asyncio.create_task(store.remember("A memory queued during the initial open."))
        await asyncio.sleep(0)
        assert not any(task.done() for task in (opening, closing, waiting))
    finally:
        blocker.rollback()
        blocker.close()

    try:
        await opening
        await closing
        try:
            outcome = (await waiting).op
        except StoreClosed:
            outcome = "StoreClosed"
        active = (await store.stats())["active"]
        print("Expected: StoreClosed and 0 active memories.")
        print(f"Got: {outcome} and {active} active memories.")
        return outcome == "add" and active == 1
    finally:
        await store.close()


folder = Path(tempfile.mkdtemp())
try:
    defect = asyncio.run(asyncio.wait_for(reproduce(folder), timeout=10))
finally:
    shutil.rmtree(folder)
raise SystemExit(int(defect))
