"""SQLite's NumPy integer binding hides an existing memory and its history."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


async def get_text(store, memory_id):
    try:
        return (await store.get(memory_id))["text"]
    except KeyError:
        return "KeyError"


async def reproduce(folder):
    async with vm.MemoryStore(str(Path(folder) / "memory.db"), vm.HashingEmbedder()) as store:
        mid = (await store.remember("original fact")).memory_id
        await store.forget(mid)
        expected = (await get_text(store, mid), [row["text"] for row in await store.history(mid)])
        numpy_id = np.int64(mid)
        actual = (await get_text(store, numpy_id), [row["text"] for row in await store.history(numpy_id)])
        print(f"same numeric id: {mid == numpy_id}")
        print(f"expected NumPy id lookup: {expected}")
        print(f"got: {actual}")
        return expected == ("original fact", ["original fact"]) and actual == ("KeyError", [])


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
