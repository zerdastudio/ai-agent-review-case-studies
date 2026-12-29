"""A query's dimension check can reject the exact space present when it searches."""
import asyncio
from pathlib import Path
import logging
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Endpoint:
    model_id = "endpoint@native"

    def __init__(self, dimensions):
        self.dimensions = dimensions
        self.query_started = asyncio.Event()
        self.release_query = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == vm.QUERY:
            self.query_started.set()
            await self.release_query.wait()
        return [[1.0] + [0.0] * (self.dimensions - 1) for _ in texts]


async def reproduce(folder):
    endpoint = Endpoint(2)
    backup = vm.HashingEmbedder(8)
    async with vm.MemoryStore(str(Path(folder) / "memory.db"), vm.EmbedderChain([endpoint, backup])) as store:
        await store.remember("original fact")
        query = asyncio.create_task(store.recall("original fact"))
        await asyncio.wait_for(endpoint.query_started.wait(), 2)
        try:
            endpoint.dimensions = 3
            changed = await store.reembed(endpoint)
        finally:
            endpoint.release_query.set()
        crossing = [hit.text for hit in await asyncio.wait_for(query, 2)]
        subsequent = [hit.text for hit in await store.recall("original fact")]
        print(f"reembed moved {changed} row; active spaces {(await store.stats())['by_model']}")
        print("expected crossing query: ['original fact']")
        print(f"got crossing query: {crossing}; subsequent query: {subsequent}")
        return changed == 1 and crossing == [] and subsequent == ["original fact"]


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
