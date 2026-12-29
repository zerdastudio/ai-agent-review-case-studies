import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore

logging.getLogger("vector_memory").disabled = True


class Model:
    model_id = "model@native"

    def __init__(self, dimensions):
        self.dimensions = dimensions
        self.refuse = None
        self.calls = []

    async def embed(self, texts, kind):
        self.calls.extend(texts)
        if self.refuse in texts:
            raise TimeoutError("provider refused " + self.refuse)
        return [[float(text == "first"), float(text == "second")]
                + [0.0] * (self.dimensions - 2) for text in texts]


async def reproduce(path):
    old = Model(2)
    new = Model(3)
    async with MemoryStore(path, old) as store:
        await store.remember("first")
        await store.remember("second")
        new.refuse = "second"
        try:
            await store.reembed(new, batch=1)
        except EmbeddingError:
            pass
        before = (await store.stats())["by_model"]
        new.refuse = "first"
        new.calls.clear()
        try:
            retry = await store.reembed(new, batch=1)
        except EmbeddingError:
            retry = "EmbeddingError"
        return before, retry, new.calls, (await store.stats())["by_model"]


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        before, retry, called, after = asyncio.run(reproduce(folder / "memory.db"))
        print("expected: retry moves the remaining 'second' row to three dimensions")
        print(f"got: before={before}, retry={retry!r}, requested={called!r}, after={after}")
        split = {"model@native (2 numbers)": 1, "model@native (3 numbers)": 1}
        sys.exit(int(before == split and retry == "EmbeddingError"
                     and called == ["first"] and after == before))
    finally:
        shutil.rmtree(folder)
