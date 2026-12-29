"""Float32 unit-vector storage can give identical embeddings nonzero distance."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class ConstantEmbedder:
    model_id = "constant@2"

    async def embed(self, texts, kind):
        return [[1.0, 1.0] for _ in texts]


async def reproduce(folder):
    async with vm.MemoryStore(str(Path(folder) / "memory.db"), ConstantEmbedder(),
                              update_distance=1e-8, merge_distance=2e-8) as store:
        first = await store.remember("exact same fact")
        [hit] = await store.recall("exact same fact")
        second = await store.remember("exact same fact")
        active = (await store.stats())["active"]
        print("expected exact self-distance: 0.0; second decision: update; active rows: 1")
        print(f"got self-distance: {hit.distance!r}; second decision: {second.op}; active rows: {active}")
        return (
            hit.distance > 0 and second.op == "add"
            and first.memory_id != second.memory_id and active == 2
        )


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
