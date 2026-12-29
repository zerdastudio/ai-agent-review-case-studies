import asyncio
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Primary:
    model_id = "primary@8"

    def __init__(self):
        self.started = asyncio.Event()
        self.pending = None

    async def request(self):
        self.started.set()
        await asyncio.Event().wait()

    async def embed(self, texts, kind):
        self.pending = asyncio.create_task(self.request())
        return await self.pending


async def run(path):
    primary = Primary()
    backup = HashingEmbedder(8, name="backup")
    async with MemoryStore(str(path), EmbedderChain([primary, backup])) as store:
        remember = asyncio.create_task(store.remember("A deployment window"))
        await primary.started.wait()
        # The provider shuts down its own pending request, with no caller cancellation.
        primary.pending.cancel()
        try:
            decision = await remember
            outcome = decision.model_id
        except asyncio.CancelledError:
            outcome = "CancelledError"
        active = (await store.stats())["active"]
        print("expected: backup@8 and 1 active memory after the provider's request stops")
        print(f"got: {outcome}, {active} active memories, {remember.cancelling()} caller cancellation requests")
        return outcome == "CancelledError" and active == 0 and remember.cancelling() == 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
