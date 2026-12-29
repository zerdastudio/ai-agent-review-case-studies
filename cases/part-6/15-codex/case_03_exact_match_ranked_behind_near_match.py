import asyncio
import math
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "offline@2"
    vectors = {"exact fact": [1.0, 1.0], "near fact": [1.0, 1.0001]}

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def reproduce(folder):
    # Keep both facts without disabling cosine ranking.
    async with vm.MemoryStore(folder / "memory.db", Embedder(), update_distance=0) as store:
        await store.remember("exact fact")
        await store.remember("near fact")
        [first, second] = await store.recall("exact fact", k=2)
        print("Expected: exact fact first at distance 0.0, followed by near fact")
        print("Cosine distance to the near vector before float32 rounding:",
              1 - 2.0001 / (math.hypot(1, 1) * math.hypot(1, 1.0001)))
        print("Got:", [(hit.text, hit.distance) for hit in (first, second)])
        return (first.text, first.distance) != ("exact fact", 0.0)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
