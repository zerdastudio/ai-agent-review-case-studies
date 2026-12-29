import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

logging.getLogger("vector_memory").addHandler(logging.NullHandler())


class Primary:
    model_id = "primary@8"

    async def embed(self, texts, kind):
        # A failed lookup for an integer request ID larger than Python's formatting limit.
        raise KeyError(10 ** 5000)


async def run(path):
    backup = HashingEmbedder(8, name="backup")
    async with MemoryStore(str(path), EmbedderChain([Primary(), backup])) as store:
        try:
            result = (await store.remember("A deployment window")).model_id
        except (ValueError, EmbeddingError) as error:
            result = f"{type(error).__name__}: {error}"
        active = (await store.stats())["active"]
        print("expected: backup@8 and 1 active memory after the lookup fails")
        print(f"got: {result}, {active} active memories")
        return result.startswith("ValueError: Exceeds the limit") and active == 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    original_limit = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(4300)
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        sys.set_int_max_str_digits(original_limit)
        shutil.rmtree(folder)
