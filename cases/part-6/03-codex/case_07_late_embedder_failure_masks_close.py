import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore, StoreClosed

logging.getLogger("vector_memory").disabled = True


class Provider:
    model_id = "provider@2"

    def __init__(self):
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["pending fact"]:
            self.started.set()
            await self.release.wait()
            raise ConnectionError("provider disconnected")
        return [[1.0, 0.0] for _ in texts]


async def reproduce(path):
    provider = Provider()
    async with MemoryStore(path, provider) as store:
        waiting = asyncio.create_task(store.remember("pending fact"))
        try:
            await asyncio.wait_for(provider.started.wait(), 2)
            await store.close()
            await store.open()
        finally:
            provider.release.set()
        try:
            outcome = (await waiting).op
        except (EmbeddingError, StoreClosed) as error:
            outcome = type(error).__name__
        return outcome, (await store.remember("fresh fact")).op


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        outcome, fresh = asyncio.run(reproduce(folder / "memory.db"))
        print("expected: pending remember raises StoreClosed and fresh remember adds")
        print(f"got: pending={outcome!r}, fresh={fresh!r}")
        sys.exit(int(outcome == "EmbeddingError" and fresh == "add"))
    finally:
        shutil.rmtree(folder)
