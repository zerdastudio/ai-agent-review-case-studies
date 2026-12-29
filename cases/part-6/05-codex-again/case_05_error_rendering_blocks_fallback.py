import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class ProviderError(Exception):
    def __str__(self):
        # The provider attached a response body that is invalid UTF-8.
        return b"\xff".decode("utf-8")


class Unavailable:
    model_id = "unavailable@native"

    async def embed(self, texts, kind):
        raise ProviderError()


async def reproduce(path):
    backup = HashingEmbedder(32)
    chain = EmbedderChain([Unavailable(), backup])
    async with MemoryStore(str(path), chain) as store:
        try:
            decision = await store.remember("unpaid invoice")
            result = f"{decision.op} under {decision.model_id}"
        except UnicodeDecodeError as error:
            result = type(error).__name__
        active = (await store.stats())["active"]

    print(f"Expected: add under {backup.model_id}, active=1.")
    print(f"Got: {result}, active={active}.")
    return result == "UnicodeDecodeError" and active == 0


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder / "memory.db"))
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
