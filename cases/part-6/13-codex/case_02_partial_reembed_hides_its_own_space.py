"""A failed migration makes its successfully moved rows unsearchable by their embedder."""
import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, EmbeddingError, MemoryStore

logging.disable(logging.CRITICAL)


class Model:
    model_id = "model@native"

    def __init__(self, size, fail_after=None):
        self.size = size
        self.fail_after = fail_after
        self.calls = 0

    async def embed(self, texts, kind):
        self.calls += 1
        if self.fail_after is not None and self.calls > self.fail_after:
            raise OSError("provider unavailable")
        return [[float(i == int(text)) for i in range(self.size)] for text in texts]


async def exercise(folder):
    async with MemoryStore(str(folder / "memory.db"), Model(3)) as store:
        for text in ("0", "1", "2"):
            await store.remember(text)
        try:
            # The first call learns the new size and the second moves row 1.
            await store.reembed(Model(4, fail_after=2), batch=1)
        except EmbeddingError:
            pass
        spaces = (await store.stats())["by_model"]
        print(f"Active spaces after reembed fails: {spaces}")
        store.chain = EmbedderChain([Model(4)])
        print("Expected: recall from the 4-number space finds the moved text '0'")
        try:
            actual = [hit.text for hit in await store.recall("0")]
        except EmbeddingError as exc:
            actual = str(exc)
        print(f"Got: {actual}")
        return (
            spaces == {"model@native (3 numbers)": 2, "model@native (4 numbers)": 1}
            and isinstance(actual, str)
            and "whose vectors here have 3" in actual
        )


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
