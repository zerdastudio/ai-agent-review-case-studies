"""A remember waiting for an opening connection can write after a queued close."""
import asyncio
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


async def reproduce(folder):
    path = str(Path(folder) / "memory.db")
    store = vm.MemoryStore(path, vm.HashingEmbedder())
    async with store:
        await store.remember("original fact")

    blocker = sqlite3.connect(path)
    try:
        # Keep the opening worker from reading SQLite's schema until all three
        # operations have entered the store.
        blocker.execute("BEGIN EXCLUSIVE")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        closing = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        waiting = asyncio.create_task(store.remember("unrelated update"))
        await asyncio.sleep(0)
        assert not any(task.done() for task in (opening, closing, waiting))
    finally:
        blocker.rollback()
        blocker.close()

    try:
        await asyncio.wait_for(asyncio.gather(opening, closing), 3)
        try:
            outcome = (await asyncio.wait_for(waiting, 3)).op
        except vm.StoreClosed:
            outcome = "StoreClosed"
        active = (await store.stats())["active"]
        print("expected call queued before the close completed: StoreClosed; active rows: 1")
        print(f"got: {outcome}; active rows: {active}")
        return outcome == "add" and active == 2
    finally:
        await store.close()


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
