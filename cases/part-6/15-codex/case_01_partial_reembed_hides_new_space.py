import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "model@native"

    def __init__(self, dims, successful_calls=None):
        self.dims = dims
        self.successful_calls = successful_calls
        self.calls = 0

    async def embed(self, texts, kind):
        self.calls += 1
        if self.successful_calls is not None and self.calls > self.successful_calls:
            raise ConnectionError("provider stopped during migration")
        return [[1.0] + [0.0] * (self.dims - 1) for _ in texts]


async def reproduce(folder):
    async with vm.MemoryStore(folder / "memory.db", Embedder(3), update_distance=0) as store:
        for text in ("first fact", "second fact", "third fact"):
            await store.remember(text)
        try:
            await store.reembed(Embedder(4, successful_calls=2), batch=1)
        except vm.EmbeddingError as error:
            print("Migration stopped:", error)
        spaces = (await store.stats())["by_model"]
        print("Active spaces:", spaces)
        store.chain = vm.EmbedderChain([Embedder(4)])
        print("Expected: four-dimensional query recalls ['first fact']")
        try:
            observed = [hit.text for hit in await store.recall("first fact")]
        except vm.EmbeddingError as error:
            observed = f"{type(error).__name__}: {error}"
        print("Got:", observed)
        return spaces.get("model@native (4 numbers)") == 1 and observed != ["first fact"]


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
