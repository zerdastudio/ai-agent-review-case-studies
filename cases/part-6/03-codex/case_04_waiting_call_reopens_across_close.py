import asyncio
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def reproduce(path):
    store = MemoryStore(path, HashingEmbedder())
    async with store:
        await store.remember("original")
    blocker = sqlite3.connect(path)
    try:
        # Keep SQLite's first schema read pending while close and remember queue.
        blocker.execute("BEGIN EXCLUSIVE")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        closing = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        waiting = asyncio.create_task(store.remember("queued astronomy"))
        await asyncio.sleep(0)
        queued = not opening.done() and not closing.done() and not waiting.done()
        blocker.commit()
        await asyncio.wait_for(asyncio.gather(opening, closing, return_exceptions=True), 7)
        try:
            outcome = (await asyncio.wait_for(waiting, 7)).op
        except StoreClosed:
            outcome = "StoreClosed"
        active = (await store.stats())["active"]
        return queued, outcome, active
    finally:
        blocker.close()
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        queued, outcome, active = asyncio.run(reproduce(folder / "memory.db"))
        print("expected: call waiting at close raises StoreClosed; one active memory")
        print(f"got: all calls queued={queued}, remember={outcome!r}, active={active}")
        sys.exit(int(queued and outcome == "add" and active == 2))
    finally:
        shutil.rmtree(folder)
