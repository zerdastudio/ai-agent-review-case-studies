import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder

logging.disable(logging.CRITICAL)


class OfflineEndpoint(OpenAIEmbedder):
    """Exercise the real adapter with an in-process embeddings endpoint."""

    def __init__(self):
        client = SimpleNamespace(embeddings=SimpleNamespace(create=self.create))
        super().__init__("local-model", dimensions=2, client=client)

    async def create(self, *, model, input, dimensions):
        data = [SimpleNamespace(index=i, embedding={1: 0.25, 2: 0.75}) for i, _ in enumerate(input)]
        return SimpleNamespace(data=data)


async def reproduce(folder):
    backup = HashingEmbedder(8)
    embedder = EmbedderChain([OfflineEndpoint(), backup])
    async with MemoryStore(folder / "memory.db", embedder) as store:
        first = await store.remember("apple")
        second = await store.remember("banana")
        return backup.model_id, [first.model_id, second.model_id], second.op, (await store.stats())["active"]


folder = Path(tempfile.mkdtemp())
try:
    backup, stamps, second_op, active = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print(f"Expected: mapping rejected, stamps={[backup, backup]!r}, second operation='add', active=2.")
print(f"Got: stamps={stamps!r}, second operation={second_op!r}, active={active}")
sys.exit(1 if stamps == ["local-model@2", "local-model@2"] and second_op == "update" and active == 1 else 0)
