"""A primary error that cannot be formatted prevents a working fallback."""
import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)


class FailedProvider:
    model_id = "failed@native"

    async def embed(self, texts, kind):
        # A numeric detail is valid in Exception.args, even when Python
        # refuses to turn that integer into decimal text.
        raise ValueError(10**5000)


async def exercise(folder):
    fallback = HashingEmbedder()
    chain = EmbedderChain([FailedProvider(), fallback])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        try:
            decision = await store.remember("client pays monthly")
            result = (decision.op, decision.model_id)
        except ValueError as exc:
            result = (type(exc).__name__, str(exc))
        active = (await store.stats())["active"]
        print(f"Expected: ('add', {fallback.model_id!r}), 1 active memory")
        print(f"Got: {result!r}; active memories: {active}")
        return result[0] == "ValueError" and "integer string conversion" in result[1] and active == 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    original_limit = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(4300)
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        sys.set_int_max_str_digits(original_limit)
        shutil.rmtree(folder)
