import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore, StoreClosed

logging.disable(logging.CRITICAL)


class Provider:
    model_id = "offline"

    def __init__(self):
        self.hashing = HashingEmbedder()
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["pending fact"]:
            self.started.set()
            await self.release.wait()
            raise ConnectionError("provider failed after close")
        return await self.hashing.embed(texts, kind)


async def reproduce(folder):
    provider = Provider()
    async with MemoryStore(str(folder / "memory.db"), provider) as memory:
        await memory.remember("existing fact")
        task = asyncio.create_task(memory.remember("pending fact"))
        await provider.started.wait()
        try:
            await memory.close()
            reopened_count = (await memory.stats())["active"]
        finally:
            provider.release.set()
        try:
            result = (await task).op
        except (EmbeddingError, StoreClosed) as exc:
            result = type(exc).__name__
        print("Expected: StoreClosed for the unfinished call whose connection closed")
        print(f"Got: {result}; reopened store had {reopened_count} active row")
        return result == "EmbeddingError" and reopened_count == 1


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(asyncio.wait_for(reproduce(folder), timeout=5))))
    finally:
        shutil.rmtree(folder)
