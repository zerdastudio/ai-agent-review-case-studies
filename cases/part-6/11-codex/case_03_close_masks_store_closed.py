"""A provider error leaks from a recall that is invalidated by close."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


class PausedProvider(HashingEmbedder):
    def __init__(self):
        super().__init__()
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == "query":
            self.started.set()
            await self.release.wait()
            raise ConnectionError("provider disconnected")
        return await super().embed(texts, kind)


async def reproduce(folder):
    provider = PausedProvider()
    async with MemoryStore(str(folder / "memory.db"), provider) as store:
        await store.remember("A stored fact")
        pending = asyncio.create_task(store.recall("A stored fact"))
        try:
            await asyncio.wait_for(provider.started.wait(), timeout=3)
            await store.close()
            await store.open()
        finally:
            provider.release.set()
        try:
            await asyncio.wait_for(pending, timeout=3)
        except Exception as error:
            observed = type(error).__name__
        else:
            observed = "successful recall"
        print("Expected the waiting recall to raise StoreClosed")
        print(f"Got {observed}; reopened store has {(await store.stats())['active']} active memory")
        return observed not in {StoreClosed.__name__, "successful recall"}


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
