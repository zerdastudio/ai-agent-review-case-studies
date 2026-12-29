"""A remember waiting for the first connection writes after close."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "offline@2"

    async def embed(self, texts, kind):
        return [[1.0, 0.0] if text == "existing" else [0.0, 1.0] for text in texts]


async def reproduce(folder):
    path = str(folder / "memory.db")
    store = vm.MemoryStore(path, Embedder())
    await store.remember("existing")
    await store.close()

    with closing(sqlite3.connect(path)) as blocker:
        blocker.execute("BEGIN EXCLUSIVE")
        opening = asyncio.create_task(store.open())
        await asyncio.sleep(0)
        closing_store = asyncio.create_task(store.close())
        await asyncio.sleep(0)
        writing = asyncio.create_task(store.remember("waiting"))
        await asyncio.sleep(0)
        print(f"Before SQLite is released: open, close and remember pending = "
              f"{tuple(not task.done() for task in (opening, closing_store, writing))}")
        blocker.rollback()

    try:
        _, _, result = await asyncio.wait_for(
            asyncio.gather(opening, closing_store, writing, return_exceptions=True), 8
        )
        outcome = type(result).__name__ if isinstance(result, BaseException) else result.op
        with closing(sqlite3.connect(path)) as reader:
            rows = reader.execute("SELECT text FROM memories ORDER BY id").fetchall()
        print("Expected: StoreClosed and rows [('existing',)]")
        print(f"Got: {outcome} and rows {rows}")
        return outcome == "add" and rows == [("existing",), ("waiting",)]
    finally:
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
