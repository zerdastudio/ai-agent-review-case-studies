"""A provider's independently cancelled task cancels a live caller."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

TEXT = "The invoice is payable in thirty days."


class CancelledProvider:
    model_id = "cancelled@2"

    async def embed(self, texts, kind):
        # The provider's backend drops its own request. It never cancels the caller.
        request = asyncio.create_task(asyncio.sleep(0, result=[[1.0, 0.0] for _ in texts]))
        request.cancel()
        return await request


async def run(folder):
    fallback = HashingEmbedder(name="fallback")
    chain = EmbedderChain([CancelledProvider(), fallback])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        try:
            decision = await store.remember(TEXT)
            result = (decision.op, decision.model_id)
        except asyncio.CancelledError:
            result = "CancelledError"
        cancellation_requests = asyncio.current_task().cancelling()
        active = (await store.stats())["active"]

    expected = ("add", fallback.model_id)
    print(f"Expected {expected!r}, active=1")
    print(f"Got {result!r}, active={active}, caller cancellation requests={cancellation_requests}")
    return result != expected or active != 1


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
