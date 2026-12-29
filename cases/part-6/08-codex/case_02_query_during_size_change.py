"""Recall validates a provider reply against dimensions from before a reembed."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore

logging.disable(logging.CRITICAL)


class Provider:
    model_id = "service@native"

    def __init__(self, dims):
        self.dims = dims
        self.query_started = asyncio.Event()
        self.reply_ready = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == "query":
            self.query_started.set()
            await self.reply_ready.wait()
        return [[1.0] + [0.0] * (self.dims - 1) for _ in texts]


async def check(folder):
    service = Provider(2)
    async with MemoryStore(str(folder / "memory.db"), service) as store:
        memory = await store.remember("green lantern")
        service.dims = 3
        search = asyncio.create_task(store.recall("green lantern"))
        await service.query_started.wait()
        await store.reembed(Provider(3))
        service.reply_ready.set()
        try:
            actual = [hit.id for hit in await search]
        except EmbeddingError as error:
            actual = f"{type(error).__name__}: {error}"
        control = [hit.id for hit in await store.recall("green lantern")]
        expected = [memory.memory_id]
        print(f"Expected IDs once the provider replies after reembed: {expected}")
        print(f"Actual in-flight recall: {actual}")
        print(f"Fresh recall with the same provider reply: {control}")
        return control == expected and actual != expected


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        result = asyncio.run(asyncio.wait_for(check(folder), timeout=5))
    finally:
        shutil.rmtree(folder)
    sys.exit(result)
