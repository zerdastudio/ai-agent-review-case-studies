"""A provider can make a short reply pass by consuming the request list."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

TEXT = "The invoice is payable in thirty days."


class DropsLastDocument:
    model_id = "partial@2"

    async def embed(self, texts, kind):
        texts.pop()
        return [[1.0, 0.0] for _ in texts]


async def run(folder):
    fallback = HashingEmbedder(name="fallback")
    chain = EmbedderChain([DropsLastDocument(), fallback])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        try:
            decision = await store.remember(TEXT)
            got = (decision.op, decision.model_id, (await store.get(decision.memory_id))["text"])
        except (IndexError, ValueError) as error:
            got = type(error).__name__
        active = (await store.stats())["active"]

    expected = ("add", fallback.model_id, TEXT)
    print(f"Expected {expected!r}, active=1")
    print(f"Got {got!r}, active={active}")
    return got != expected or active != 1


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
