import asyncio
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def reproduce(folder):
    home = folder / "first"
    elsewhere = folder / "second"
    home.mkdir()
    elsewhere.mkdir()
    original_cwd = Path.cwd()
    try:
        os.chdir(home)
        store = MemoryStore("memory.db", HashingEmbedder())
        async with store:
            await store.remember("office hours")
        os.chdir(elsewhere)
        async with MemoryStore("memory.db", HashingEmbedder()) as other:
            await other.remember("airport schedule")
        async with store:
            reopened = (await store.get(1))["text"]
        async with MemoryStore(home / "memory.db", HashingEmbedder()) as original:
            on_disk = (await original.get(1))["text"]
        return reopened, on_disk
    finally:
        os.chdir(original_cwd)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        reopened, on_disk = asyncio.run(reproduce(folder))
        print("expected: reopening the original store returns 'office hours'")
        print(f"got: reopened={reopened!r}, original database={on_disk!r}")
        sys.exit(int(on_disk == "office hours" and reopened != on_disk))
    finally:
        shutil.rmtree(folder)
