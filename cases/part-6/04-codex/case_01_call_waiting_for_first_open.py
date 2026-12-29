import asyncio
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


async def run(path):
    store = MemoryStore(str(path), HashingEmbedder())
    blocker = sqlite3.connect(path)
    blocker.execute("BEGIN EXCLUSIVE")
    try:
        # Keep schema creation in flight while close and remember queue, in that order.
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        closing = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        remembering = asyncio.create_task(store.remember("A call queued before close"))
        await asyncio.sleep(0)
        blocker.rollback()
        await opening
        await closing
        try:
            decision = await remembering
            outcome = decision.op
        except StoreClosed:
            outcome = "StoreClosed"
        active = (await store.stats())["active"]
        print("expected: StoreClosed and 0 active memories")
        print(f"got: {outcome} and {active} active memories")
        return outcome == "add" and active == 1
    finally:
        blocker.close()
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
