import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbeddingError, MemoryStore

logging.disable(logging.CRITICAL)


class Model:
    model_id = "model@native"
    positions = {"alpha": 0, "bravo": 1, "charlie": 2}

    def __init__(self, dims, fail_on=None):
        self.dims = dims
        self.fail_on = fail_on

    async def embed(self, texts, kind):
        if kind != QUERY and self.fail_on in texts:
            raise ConnectionError("migration interrupted")
        return [[float(i == self.positions[t]) for i in range(self.dims)] for t in texts]


async def reproduce(folder):
    path = folder / "memory.db"
    async with MemoryStore(path, Model(3)) as original:
        for text in Model.positions:
            await original.remember(text)

    model = Model(4, fail_on="bravo")
    async with MemoryStore(path, model) as store:
        try:
            await store.reembed(model, batch=1)
        except EmbeddingError:
            pass
        spaces = (await store.stats())["by_model"]
        try:
            hits = [hit.text for hit in await store.recall("alpha")]
        except EmbeddingError as error:
            hits = f"{type(error).__name__}: {error}"
        model.fail_on = None
        await store.reembed(model, batch=1)
        repaired = [hit.text for hit in await store.recall("alpha", k=1)]
        return spaces, hits, repaired


folder = Path(tempfile.mkdtemp())
try:
    spaces, hits, repaired = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: a size-four query finds ['alpha'] while that space contains one memory.")
print(f"Got: spaces={spaces}, recall={hits!r}, recall after retry={repaired}")
split = spaces == {"model@native (3 numbers)": 2, "model@native (4 numbers)": 1}
sys.exit(1 if split and hits != ["alpha"] and repaired == ["alpha"] else 0)
