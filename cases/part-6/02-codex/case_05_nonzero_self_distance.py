"""One stored vector has a nonzero cosine distance from itself."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "offline@2"

    async def embed(self, texts, kind):
        return [[1.0, 1.0] for _ in texts]


async def reproduce(folder):
    async with vm.MemoryStore(str(folder / "memory.db"), Embedder(),
                              update_distance=1e-8, merge_distance=2e-8) as store:
        first = await store.remember("same fact")
        [hit] = await store.recall("same fact")
        decision = await store.remember("same fact")
        count = (await store.stats())["active"]
    print(f"Expected: self-distance 0, update #{first.memory_id}, active rows 1")
    print(f"Got: self-distance {hit.distance:.12g}, {decision.op} #{decision.memory_id}, active rows {count}")
    return hit.distance > 0 and decision.op == "add" and count == 2


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
