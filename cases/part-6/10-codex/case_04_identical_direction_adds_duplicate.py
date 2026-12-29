import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


class Diagonal:
    model_id = "diagonal@2"

    async def embed(self, texts, kind):
        return [[1.0, 1.0] for _ in texts]


async def reproduce(folder):
    async with MemoryStore(
        folder / "memory.db", Diagonal(), update_distance=1e-8, merge_distance=4e-8
    ) as store:
        first = await store.remember("same fact")
        hit = (await store.recall("same fact"))[0]
        second = await store.remember("same fact")
        return first, hit, second, (await store.stats())["active"]


folder = Path(tempfile.mkdtemp())
try:
    first, hit, second, active = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: identical vectors have recall distance 0.0, the second write updates, and one row is active.")
print(f"Got: recall distance={hit.distance}, decision distance={second.distance}, "
      f"second operation={second.op!r}, active={active}")
sys.exit(1 if hit.distance > 0 and second.op == "add" and first.memory_id != second.memory_id and active == 2 else 0)
