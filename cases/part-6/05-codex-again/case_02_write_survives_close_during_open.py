import asyncio
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def reproduce(path):
    store = MemoryStore(str(path), HashingEmbedder())
    # Hold the first SQLite open in schema setup while close and remember queue.
    blocker = sqlite3.connect(path)
    try:
        blocker.execute("BEGIN EXCLUSIVE")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        closing = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        writing = asyncio.create_task(store.remember("unpaid invoice"))
        await asyncio.sleep(0)
        pending = not any(task.done() for task in (opening, closing, writing))
    finally:
        blocker.rollback()
        blocker.close()

    try:
        await asyncio.wait_for(asyncio.gather(opening, closing), timeout=7)
        try:
            result = (await asyncio.wait_for(writing, timeout=7)).op
        except StoreClosed:
            result = "StoreClosed"
        active = (await store.stats())["active"]
        print("Expected: StoreClosed and active=0 for a write waiting before close completes.")
        print(f"Got: {result}, active={active}; all three calls queued before unlocking SQLite: {pending}")
        return pending and result == "add" and active == 1
    finally:
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder / "memory.db"))
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
