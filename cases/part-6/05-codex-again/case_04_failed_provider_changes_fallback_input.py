import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class QueueEmbedder:
    model_id = "queue-provider@native"

    async def embed(self, texts, kind):
        # Consume the request being sent before the provider connection fails.
        texts.pop(0)
        raise ConnectionError("provider disconnected")


async def reproduce(path):
    backup = HashingEmbedder(32)
    chain = EmbedderChain([QueueEmbedder(), backup])
    async with MemoryStore(str(path), chain) as store:
        try:
            decision = await store.remember("unpaid invoice")
            result = f"{decision.op} under {decision.model_id}"
        except IndexError as error:
            result = f"IndexError: {error}"
        active = (await store.stats())["active"]

    print(f"Expected: add under {backup.model_id}, active=1.")
    print(f"Got: {result}, active={active}.")
    return result.startswith("IndexError:") and active == 0


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder / "memory.db"))
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
