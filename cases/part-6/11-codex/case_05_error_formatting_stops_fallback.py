"""Rendering a primary provider error aborts fallback."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class FailedCall:
    model_id = "primary@2"

    async def embed(self, texts, kind):
        # The provider attached a numeric diagnostic that Python cannot render
        # under its decimal integer conversion limit.
        raise ConnectionError(10 ** 1000)


async def reproduce(folder):
    fallback = HashingEmbedder(name="fallback")
    async with MemoryStore(str(folder / "memory.db"), EmbedderChain([FailedCall(), fallback])) as store:
        try:
            decision = await store.remember("A new fact")
            outcome = f"{decision.op} through {decision.model_id}"
        except Exception as error:
            outcome = type(error).__name__
        active = (await store.stats())["active"]
        print(f"Expected add through {fallback.model_id}; 1 active memory")
        print(f"Got {outcome}; {active} active memory")
        return outcome == "ValueError" and active == 0


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    previous_limit = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        sys.set_int_max_str_digits(previous_limit)
        shutil.rmtree(folder)
