import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Primary:
    model_id = "primary"

    async def embed(self, texts, kind):
        response = asyncio.create_task(asyncio.sleep(0))
        response.cancel()  # Only the provider's own response task was cancelled.
        return await response


async def reproduce(folder):
    chain = EmbedderChain([Primary(), HashingEmbedder(64, name="backup")])
    async with MemoryStore(str(folder / "memory.db"), chain) as memory:
        pending = asyncio.create_task(memory.remember("deploy schedule"))
        try:
            decision = await pending
            outcome = f"{decision.op} under {decision.model_id}"
        except asyncio.CancelledError:
            outcome = "CancelledError"
        active = (await memory.stats())["active"]
        cancellation_requests = pending.cancelling()
        print("Expected: add under backup@64, with one active row")
        print(f"Got: {outcome}; active rows={active}; caller cancellation requests={cancellation_requests}")
        return outcome == "CancelledError" and active == 0 and cancellation_requests == 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
