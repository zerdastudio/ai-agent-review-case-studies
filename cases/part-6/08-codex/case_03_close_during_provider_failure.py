"""A provider failure escapes a call that was waiting when the store closed."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore, StoreClosed

logging.disable(logging.CRITICAL)


class Provider(HashingEmbedder):
    def __init__(self):
        super().__init__(32)
        self.waiting = asyncio.Event()
        self.closed = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["new green lantern"]:
            self.waiting.set()
            await self.closed.wait()
            raise ConnectionError("provider offline")
        return await super().embed(texts, kind)


async def check(folder):
    provider = Provider()
    async with MemoryStore(str(folder / "memory.db"), provider) as store:
        remember = asyncio.create_task(store.remember("new green lantern"))
        await provider.waiting.wait()
        await store.close()
        await store.open()
        provider.closed.set()
        try:
            actual = (await remember).op
        except (StoreClosed, EmbeddingError) as error:
            actual = type(error).__name__
        active = (await store.stats())["active"]
        print("Expected interrupted remember: StoreClosed")
        print(f"Actual interrupted remember:   {actual}")
        print(f"Expected active memories after reopening: 0; actual: {active}")
        return actual == "EmbeddingError"


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        result = asyncio.run(asyncio.wait_for(check(folder), timeout=5))
    finally:
        shutil.rmtree(folder)
    sys.exit(result)
