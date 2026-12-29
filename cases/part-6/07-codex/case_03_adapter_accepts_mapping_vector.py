"""The OpenAI-compatible adapter turns an invalid mapping into its numeric keys."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder


class MappingProvider:
    """Offline client for the OpenAIEmbedder client injection point."""

    def __init__(self):
        self.embeddings = self

    async def embed(self, texts, kind):
        return [{1: text, 0: "unexpected mapping"} for text in texts]

    async def create(self, *, model, input):
        vectors = await self.embed(input, "document")
        return SimpleNamespace(data=[
            SimpleNamespace(index=index, embedding=vector)
            for index, vector in enumerate(vectors)
        ])


async def run(folder):
    primary = OpenAIEmbedder(model="mapping", client=MappingProvider())
    fallback = HashingEmbedder(name="fallback")
    chain = EmbedderChain([primary, fallback])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        first = await store.remember("invoices payable monthly")
        second = await store.remember("warehouse entirely flooded")
        actual = (first.model_id, first.op, second.model_id, second.op, (await store.stats())["active"])

    expected = (fallback.model_id, "add", fallback.model_id, "add", 2)
    print(f"Expected (first stamp, op, second stamp, op, active): {expected!r}")
    print(f"Got      (first stamp, op, second stamp, op, active): {actual!r}")
    return actual != expected


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
