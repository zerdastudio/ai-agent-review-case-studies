"""The OpenAI adapter compares vectors across models when a configured alias changes target."""

import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore, OpenAIEmbedder


class RotatingEndpoint:
    def __init__(self):
        self.embeddings = self
        self.served_model = "embedding-a"

    async def create(self, *, model, input):
        assert model == "memory-alias"
        return SimpleNamespace(
            model=self.served_model,
            data=[SimpleNamespace(index=index, embedding=[1.0, 0.0]) for index, _ in enumerate(input)],
        )


async def run(folder):
    endpoint = RotatingEndpoint()
    adapter = OpenAIEmbedder(model="memory-alias", client=endpoint)
    async with MemoryStore(str(folder / "memory.db"), adapter) as store:
        first_model = endpoint.served_model
        first = await store.remember("The treasurer signs invoices.")
        endpoint.served_model = "embedding-b"
        try:
            second = await store.remember("Storm water flooded the warehouse.")
        except EmbeddingError:
            print("Expected isolation or refusal; got refusal of a response from another space")
            return False
        active = (await store.stats())["active"]

    print(f"Expected isolation or refusal across served models {first_model!r}, {endpoint.served_model!r}")
    print(f"Got stamps {first.model_id!r}, {second.model_id!r}; second operation={second.op}; active={active}")
    return first.model_id == second.model_id and second.op == "update" and active == 1


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
