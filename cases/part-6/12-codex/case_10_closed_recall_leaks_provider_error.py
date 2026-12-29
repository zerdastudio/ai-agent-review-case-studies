"""A recall that outlives its connection reports the stale provider's failure."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Endpoint:
    model_id = "endpoint@2"

    def __init__(self):
        self.started = asyncio.Event()
        self.finish = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == vm.QUERY:
            self.started.set()
            await self.finish.wait()
            raise ConnectionError("provider failed after the store closed")
        return [[1.0, 0.0] for _ in texts]


async def reproduce(folder):
    endpoint = Endpoint()
    async with vm.MemoryStore(str(Path(folder) / "memory.db"), endpoint) as store:
        mid = (await store.remember("original fact")).memory_id
        crossing = asyncio.create_task(store.recall("original fact"))
        await asyncio.wait_for(endpoint.started.wait(), 2)
        try:
            await store.close()
            reopened = (await store.get(mid))["text"]
        finally:
            endpoint.finish.set()
        try:
            await asyncio.wait_for(crossing, 2)
            outcome = "completed"
        except (vm.StoreClosed, vm.EmbeddingError) as exc:
            outcome = type(exc).__name__

    print(f"reopened store contains: {reopened!r}")
    print("expected pending recall to end with StoreClosed")
    print(f"got: {outcome}")
    return reopened == "original fact" and outcome == "EmbeddingError"


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
