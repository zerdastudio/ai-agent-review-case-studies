"""The OpenAI adapter turns mapping keys into a stored vector before validation."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder


class MappingEmbedder:
    model_id = "fixture@2"

    async def embed(self, texts, kind):
        return [{0: -0.5, 1: 0.5} for _ in texts]


class OfflineClient:
    """Expose the same malformed replies through the adapter's public client interface."""

    def __init__(self, provider):
        self.provider = provider
        self.embeddings = self

    async def create(self, *, model, input, **options):
        vectors = await self.provider.embed(input, "document")
        return SimpleNamespace(data=[
            SimpleNamespace(index=i, embedding=vector) for i, vector in enumerate(vectors)
        ])


async def run(folder):
    fixture = MappingEmbedder()
    backup = HashingEmbedder(8)
    adapter = OpenAIEmbedder("fixture", dimensions=2, client=OfflineClient(fixture))
    control = EmbedderChain([fixture, backup])
    adapted = EmbedderChain([adapter, backup])
    _, control_stamp = await control.embed(["Client payments"])
    async with MemoryStore(folder / "memory.db", adapted) as store:
        decision = await store.remember("Client payments")
        stored = await store.get(decision.memory_id)
    vectors, stamp = await adapted.embed(["Client payments"])
    print(f"Expected: mapping rejected through either route, with fallback {backup.model_id}")
    print(f"Got: direct {control_stamp}; adapted {vectors!r} from {stamp}; stored {stored['model_id']}")
    return int(control_stamp == backup.model_id and stamp == decision.model_id == stored["model_id"]
               and stamp == adapter.model_id and vectors == [[0.0, 1.0]])


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
