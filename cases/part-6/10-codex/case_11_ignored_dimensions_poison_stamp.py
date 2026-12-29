import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore, OpenAIEmbedder

logging.disable(logging.CRITICAL)


class OfflineEndpoint(OpenAIEmbedder):
    def __init__(self):
        self.ignore_dimensions = True
        client = SimpleNamespace(embeddings=SimpleNamespace(create=self.respond))
        super().__init__("local-model", dimensions=2, client=client)

    async def respond(self, *, model, input, dimensions):
        vector = [1.0, 0.0, 0.0] if self.ignore_dimensions else [1.0, 0.0]
        return SimpleNamespace(data=[
            SimpleNamespace(index=i, embedding=vector) for i in range(len(input))
        ])


async def reproduce(folder):
    endpoint = OfflineEndpoint()
    async with MemoryStore(folder / "memory.db", endpoint) as store:
        try:
            first = (await store.remember("standing order")).op
        except EmbeddingError:
            first = "EmbeddingError"
        endpoint.ignore_dimensions = False
        try:
            second = (await store.remember("standing order")).op
        except EmbeddingError as error:
            second = f"{type(error).__name__}: {error}"
        return first, second, (await store.stats())["by_model"]


folder = Path(tempfile.mkdtemp())
try:
    first, second, spaces = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: reject the three-number reply to dimensions=2, then add on the correct two-number reply.")
print(f"Got: first={first!r}, second={second!r}, spaces={spaces!r}")
sys.exit(1 if first == "add" and second.startswith("EmbeddingError:") and spaces == {"local-model@2": 1} else 0)
