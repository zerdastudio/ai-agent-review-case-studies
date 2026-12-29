"""Reembed accepts a different destination stamp for the second batch."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Original:
    model_id = "original@2"

    async def embed(self, texts, kind):
        return [[1.0, 0.0] if text == "first" else [0.0, 1.0] for text in texts]


class RollingEndpoint(Original):
    """Report the actual model version that serves each batch."""

    model_id = "destination-v1@2"

    async def embed(self, texts, kind):
        vectors = await super().embed(texts, kind)
        if texts == ["second"]:
            self.model_id = "destination-v2@2"
        return vectors


async def reproduce(folder):
    async with vm.MemoryStore(str(folder / "memory.db"), Original()) as store:
        await store.remember("first")
        await store.remember("second")
        try:
            outcome = await store.reembed(RollingEndpoint(), batch=1)
        except vm.EmbeddingError:
            outcome = "EmbeddingError"
        spaces = (await store.stats())["by_model"]
    print("Expected: one destination space after success, or EmbeddingError on a change of destination")
    print(f"Got: reembed returned {outcome}; spaces: {spaces}")
    return outcome == 2 and spaces == {"destination-v1@2": 1, "destination-v2@2": 1}


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
