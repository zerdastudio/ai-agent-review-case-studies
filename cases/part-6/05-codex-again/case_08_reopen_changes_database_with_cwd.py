import asyncio
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def reproduce(folder):
    first_dir, second_dir = folder / "first", folder / "second"
    first_dir.mkdir()
    second_dir.mkdir()
    os.chdir(first_dir)

    store = MemoryStore("memory.db", HashingEmbedder(32))
    try:
        inserted = await store.remember("unpaid invoice")
        await store.close()
        os.chdir(second_dir)
        active = (await store.stats())["active"]
        print(f"Expected: reopening finds row {inserted.memory_id} in the original file, active=1.")
        print(f"Got: active={active}, a second memory.db was created: {Path('memory.db').exists()}.")
        return active == 0 and Path("memory.db").exists() and (first_dir / "memory.db").exists()
    finally:
        await store.close()


if __name__ == "__main__":
    original_cwd = Path.cwd()
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder))
    finally:
        os.chdir(original_cwd)
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
