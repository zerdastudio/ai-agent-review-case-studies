import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


class Model:
    model_id = "diagonal@2"

    async def embed(self, texts, kind):
        return [[1.0, 1.0] for _ in texts]


async def reproduce(path):
    async with MemoryStore(path, Model(), update_distance=1e-8, merge_distance=4e-8) as store:
        first = await store.remember("office hours")
        [hit] = await store.recall("office hours")
        repeat = await store.remember("office hours")
        return first, hit, repeat, (await store.stats())["active"]


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        first, hit, repeat, active = asyncio.run(reproduce(folder / "memory.db"))
        print("expected: identical directions give distance 0.0, update, one active memory")
        print(f"got: hit distance={hit.distance!r}, repeat={repeat.op!r}, "
              f"repeat distance={repeat.distance!r}, active={active}")
        sys.exit(int(first.op == "add" and hit.distance > 0
                     and repeat.op == "add" and active == 2))
    finally:
        shutil.rmtree(folder)
