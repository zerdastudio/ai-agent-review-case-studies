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


class MappingEmbedder:
    model_id = "direct@2"

    async def embed(self, texts, kind):
        # The values would put the two facts in opposite directions.
        return [{0: 1.0 if text == "cats" else -1.0, 1: 0.0} for text in texts]


class LocalEndpoint:
    def __init__(self, provider):
        self.provider = provider
        self.embeddings = self

    async def create(self, *, model, input, **options):
        vectors = await self.provider.embed(input, "document")
        return SimpleNamespace(data=[
            SimpleNamespace(index=index, embedding=vector)
            for index, vector in enumerate(vectors)
        ])


async def store_two(path, provider):
    chain = EmbedderChain([provider, HashingEmbedder(64, name="backup")])
    async with MemoryStore(str(path), chain) as memory:
        first = await memory.remember("cats")
        second = await memory.remember("tax")
        return first.model_id, second.op, (await memory.stats())["active"]


async def reproduce(folder):
    provider = MappingEmbedder()
    adapted = OpenAIEmbedder("local", dimensions=2, client=LocalEndpoint(provider))
    direct = await store_two(folder / "direct.db", provider)
    got = await store_two(folder / "adapted.db", adapted)
    print("Expected with either provider path: ('backup@64', 'add', 2)")
    print("Got with direct embedder:", direct)
    print("Got with OpenAI adapter:", got)
    return direct == ("backup@64", "add", 2) and got == ("local@2", "update", 1)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
