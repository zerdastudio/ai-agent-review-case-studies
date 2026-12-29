"""The OpenAI adapter converts mapping keys into a vector before validation."""
import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder

logging.disable(logging.CRITICAL)

FACTS = ("zebra habitat", "invoice schedule")


class LocalProvider:
    """An offline embedder exposed through the adapter's public client argument."""

    model_id = "local@2"

    def __init__(self):
        self.embeddings = self

    async def embed(self, texts, kind):
        # The provider sends keyed coordinates instead of a list.
        return [{0: 1.0, 1: 0.0} if t == FACTS[0] else {0: 0.0, 1: 1.0} for t in texts]

    async def create(self, *, model, input, dimensions):
        vectors = await self.embed(input, "document")
        return SimpleNamespace(
            data=[SimpleNamespace(index=i, embedding=vector) for i, vector in enumerate(vectors)]
        )


async def exercise(folder):
    fallback = HashingEmbedder()
    provider = LocalProvider()
    adapter = OpenAIEmbedder("local", dimensions=2, client=provider)

    async def write(path, embedder):
        chain = EmbedderChain([embedder, fallback])
        async with MemoryStore(str(path), chain) as store:
            decisions = [await store.remember(fact) for fact in FACTS]
            return [(d.op, d.model_id) for d in decisions], (await store.stats())["active"]

    expected = await write(folder / "direct.db", provider)
    actual = await write(folder / "adapter.db", adapter)
    print(f"Expected (mapping rejected directly): {expected}")
    print(f"Got through OpenAIEmbedder: {actual}")
    return expected == ([("add", fallback.model_id)] * 2, 2) and actual == (
        [("add", adapter.model_id), ("update", adapter.model_id)], 1
    )


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
