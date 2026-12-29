import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore

STORE_SOURCE = str(Path(__file__).resolve().parents[1] / "src" / "vector_memory" / "store.py")


def counting_hits():
    # Observe the real SQLite worker without replacing or patching its methods.
    for frame in sys._current_frames().values():
        while frame is not None:
            code = frame.f_code
            if code.co_filename == STORE_SOURCE and code.co_name == "_count_hits":
                return True
            frame = frame.f_back
    return False


async def reproduce(folder):
    path = str(folder / "memory.db")
    async with MemoryStore(path, HashingEmbedder()) as memory:
        original = await memory.remember("deploy schedule")
        with closing(sqlite3.connect(path)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            recall = asyncio.create_task(memory.recall("deploy schedule"))
            try:
                deadline = asyncio.get_running_loop().time() + 1
                while not recall.done() and not counting_hits() and asyncio.get_running_loop().time() < deadline:
                    await asyncio.sleep(0.005)
                blocked_in_count = counting_hits()
                if blocked_in_count:
                    recall.cancel()
                    await asyncio.sleep(0)
            finally:
                lock.rollback()
            try:
                await recall
            except asyncio.CancelledError:
                outcome = "cancelled, no result delivered"
            else:
                outcome = "result delivered" if blocked_in_count else "no counter write in flight"
        hits = (await memory.get(original.memory_id))["hits"]
        print("Expected: cancelled recall delivers no result and records zero hits")
        print(f"Got: {outcome}; stored hits={hits}")
        return outcome == "cancelled, no result delivered" and hits != 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
