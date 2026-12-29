"""A partial same-stamp migration leaves a stored space that recall rejects."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Endpoint:
    model_id = "endpoint@native"

    def __init__(self, dimensions):
        self.dimensions = dimensions

    async def embed(self, texts, kind):
        if self.dimensions == 3 and kind == vm.DOCUMENT and "second" in texts:
            raise ConnectionError("migration stopped on second row")
        axis = {"first": 0, "second": 1, "third": 0}
        return [[float(i == axis[text]) for i in range(self.dimensions)] for text in texts]


async def reproduce(folder):
    endpoint = Endpoint(2)
    async with vm.MemoryStore(str(Path(folder) / "memory.db"), endpoint, update_distance=0,
                              merge_distance=0.1) as store:
        for text in ("first", "second", "third"):
            await store.remember(text)
        endpoint.dimensions = 3
        try:
            await store.reembed(endpoint, batch=1)
        except vm.EmbeddingError:
            pass
        spaces = (await store.stats())["by_model"]
        try:
            outcome = [hit.text for hit in await store.recall("first")]
        except vm.EmbeddingError as exc:
            outcome = type(exc).__name__
        print(f"spaces after the partial move: {spaces}")
        print("expected recall in the 3-dimensional space: ['first']")
        print(f"got: {outcome}")
        return spaces == {"endpoint@native (2 numbers)": 2, "endpoint@native (3 numbers)": 1} and (
            outcome == "EmbeddingError" or outcome == []
        )


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
