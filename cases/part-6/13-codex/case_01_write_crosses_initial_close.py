"""A remember queued during open can write through a close into a new connection."""
import asyncio
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def exercise(folder):
    path = str(folder / "memory.db")
    store = MemoryStore(path, HashingEmbedder())
    async with store:
        await store.remember("original fact")

    # Lock the real SQLite file so the initial open stays in progress while
    # close and remember queue behind it, in that order.
    blocker = sqlite3.connect(path)
    blocker.execute("BEGIN EXCLUSIVE")
    try:
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        closing = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        old_write = asyncio.create_task(store.remember("zebra habitat"))
        await asyncio.sleep(0)
    finally:
        blocker.close()

    try:
        await asyncio.gather(opening, closing)
        try:
            decision = await old_write
            outcome = decision.op
        except StoreClosed:
            outcome = "StoreClosed"
        active = (await store.stats())["active"]
        print("Expected: StoreClosed and 1 active memory")
        print(f"Got: {outcome} and {active} active memories")
        return outcome == "add" and active == 2
    finally:
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
