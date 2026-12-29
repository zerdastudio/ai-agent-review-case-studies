"""A remember that was waiting for the initial open goes through after close."""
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
    path = str(folder / "memory.db")
    store = MemoryStore(path, HashingEmbedder())
    await store.open()
    await store.close()

    blocker = sqlite3.connect(path)
    try:
        # Keep the new opening in flight until both other calls are queued.
        blocker.execute("BEGIN EXCLUSIVE")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        close_task = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        writing = asyncio.create_task(store.remember("A write queued before close completed"))
        await asyncio.sleep(0)
        assert not any(task.done() for task in (opening, close_task, writing))
    finally:
        blocker.rollback()
        blocker.close()

    try:
        await asyncio.wait_for(asyncio.gather(opening, close_task), 7)
        try:
            outcome = (await asyncio.wait_for(writing, 7)).op
        except StoreClosed:
            outcome = "StoreClosed"
        with closing(sqlite3.connect(path)) as check:
            rows = check.execute("SELECT text FROM memories").fetchall()
        print("Expected the waiting write to raise StoreClosed and leave no stored text.")
        print(f"Got {outcome}; persisted texts: {[row[0] for row in rows]}")
        return int(outcome == "add" and bool(rows))
    finally:
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
