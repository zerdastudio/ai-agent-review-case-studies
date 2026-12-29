"""An embedding failure bypasses the connection check after close and reopen."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore, StoreClosed


class PausedEmbedder(HashingEmbedder):
    def __init__(self):
        super().__init__()
        self.started = asyncio.Event()
        self.resume = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["New invoice notice."]:
            self.started.set()
            await self.resume.wait()
            raise ConnectionError("provider disconnected")
        return await super().embed(texts, kind)


async def run(folder):
    embedder = PausedEmbedder()
    store = MemoryStore(str(folder / "memory.db"), embedder)
    async with store:
        await store.remember("Original policy.")
        pending = asyncio.create_task(store.remember("New invoice notice."))
        try:
            await asyncio.wait_for(embedder.started.wait(), timeout=2)
            await store.close()
            await store.open()
        finally:
            embedder.resume.set()
        try:
            result = (await asyncio.wait_for(pending, timeout=2)).op
        except (EmbeddingError, StoreClosed) as error:
            result = type(error).__name__
        active = (await store.stats())["active"]

    print("Expected StoreClosed after reopening, active=1")
    print(f"Got {result} after reopening, active={active}")
    return result != "StoreClosed" or active != 1


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
