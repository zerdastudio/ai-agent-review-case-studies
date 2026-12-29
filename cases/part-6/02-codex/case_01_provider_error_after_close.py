"""An embedding failure from a closed connection escapes as EmbeddingError."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "offline@2"

    def __init__(self):
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["waiting"]:
            self.started.set()
            await self.release.wait()
            raise RuntimeError("offline provider unavailable")
        return [[1.0, 0.0] for _ in texts]


async def reproduce(folder):
    embedder = Embedder()
    async with vm.MemoryStore(str(folder / "memory.db"), embedder) as store:
        first = await store.remember("existing")
        waiting = asyncio.create_task(store.remember("waiting"))
        await asyncio.wait_for(embedder.started.wait(), 3)
        await store.close()
        await store.open()
        embedder.release.set()
        try:
            await asyncio.wait_for(waiting, 3)
        except (vm.EmbeddingError, vm.StoreClosed) as error:
            outcome = type(error).__name__
        else:
            outcome = "success"
        current = await store.get(first.memory_id)
    print("Expected: StoreClosed for the old call")
    print(f"Got: {outcome}; reopened store contains {current['text']!r}")
    return outcome == "EmbeddingError"


if __name__ == "__main__":
    logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
