import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbeddingError, MemoryStore

logging.getLogger("vector_memory").addHandler(logging.NullHandler())


class Embedder:
    model_id = "model@native"

    def __init__(self, size, fail_at=None):
        self.size = size
        self.fail_at = fail_at
        self.calls = 0

    async def embed(self, texts, kind):
        if kind != QUERY:
            self.calls += 1
            if self.calls == self.fail_at:
                raise RuntimeError("embedding service interrupted")
        return [[float(i == int(text[-1])) for i in range(self.size)] for text in texts]


async def run(path):
    async with MemoryStore(str(path), Embedder(3)) as store:
        for i in range(3):
            await store.remember(f"fact {i}")
        try:
            # First call learns the new size, second moves fact 0, third fails.
            await store.reembed(Embedder(4, fail_at=3), batch=1)
        except EmbeddingError:
            pass
    async with MemoryStore(str(path), Embedder(4)) as store:
        spaces = (await store.stats())["by_model"]
        try:
            result = [hit.text for hit in await store.recall("fact 0")]
        except EmbeddingError as error:
            result = f"EmbeddingError: {error}"
        print(f"got spaces: {spaces}")
        print("expected from the 4-number embedder: ['fact 0']")
        print(f"got: {result}")
        return (
            spaces == {"model@native (3 numbers)": 2, "model@native (4 numbers)": 1}
            and isinstance(result, str)
            and "whose vectors here have 3" in result
        )


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
