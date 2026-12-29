"""A query response is refused using the dimensions from before a completed migration."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbeddingError, MemoryStore

logging.getLogger("vector_memory").disabled = True


class Model:
    model_id = "model@native"

    def __init__(self, dims):
        self.dims = dims
        self.query_started = asyncio.Event()
        self.query_can_answer = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == QUERY:
            self.query_started.set()
            await self.query_can_answer.wait()
        return [[1.0] + [0.0] * (self.dims - 1) for _ in texts]


async def run(folder):
    model = Model(2)
    async with MemoryStore(str(folder / "memory.db"), model) as store:
        await store.remember("A retained memory")
        query = asyncio.create_task(store.recall("Find the memory"))
        try:
            await asyncio.wait_for(model.query_started.wait(), 2)
            assert await store.reembed(Model(3)) == 1
            model.dims = 3
        finally:
            model.query_can_answer.set()

        try:
            got = [hit.text for hit in await query]
        except EmbeddingError as error:
            got = f"EmbeddingError: {error}"
        fresh = [hit.text for hit in await store.recall("Find the memory")]
        expected = ["A retained memory"]
        print(f"Expected both queries to find the migrated memory: {expected!r}")
        print(f"Query in flight: {got}")
        print(f"Fresh query: {fresh!r}")
        return int(fresh == expected and got != expected)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
