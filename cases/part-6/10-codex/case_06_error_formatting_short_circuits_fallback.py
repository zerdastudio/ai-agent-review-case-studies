import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)


class ProviderError(RuntimeError):
    def __str__(self):
        # The provider attached an incomplete response to its exception.
        return self.args[0]["message"]


class OfflinePrimary:
    model_id = "unavailable@8"

    async def embed(self, texts, kind):
        raise ProviderError({"status": 503})


async def reproduce(folder):
    backup = HashingEmbedder(8)
    chain = EmbedderChain([OfflinePrimary(), backup])
    async with MemoryStore(folder / "memory.db", chain) as store:
        try:
            decision = await store.remember("Outstanding invoice")
            outcome = f"{decision.op} under {decision.model_id}"
        except Exception as error:
            outcome = f"{type(error).__name__}: {error}"
        return outcome, (await store.stats())["active"]


folder = Path(tempfile.mkdtemp())
try:
    outcome, active = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: add under hashing-bow@8, active=1.")
print(f"Got: {outcome}, active={active}")
sys.exit(1 if outcome == "KeyError: 'message'" and active == 0 else 0)
