import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class PausedEmbedder:
    model_id = "offline@2"

    def __init__(self):
        self.started = asyncio.Event()
        self.resume = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == vm.QUERY:
            self.started.set()
            await self.resume.wait()
            raise ConnectionError("provider failed after the store closed")
        return [[1.0, 0.0] for _ in texts]


async def reproduce(folder):
    embedder = PausedEmbedder()
    async with vm.MemoryStore(folder / "memory.db", embedder) as store:
        await store.remember("fact")
        recall = asyncio.create_task(store.recall("fact"))
        try:
            await asyncio.wait_for(embedder.started.wait(), 2)
            await store.close()
            reopened = await store.get(1)
            print("Reopened store contains:", reopened["text"])
        finally:
            embedder.resume.set()
        print("Expected: the old recall finishes or raises StoreClosed")
        try:
            observed = await recall
        except Exception as error:
            observed = error
        print("Got:", type(observed).__name__, str(observed))
        return isinstance(observed, Exception) and not isinstance(observed, vm.StoreClosed)


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
