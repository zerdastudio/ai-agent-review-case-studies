"""Different models reported by an OpenAI-compatible endpoint share one stamp."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class OfflineEndpoint(vm.OpenAIEmbedder):
    """Use the package's adapter with an in-process embeddings endpoint."""

    def __init__(self):
        self.embeddings = self
        self.serving_model = "encoder-v1"
        super().__init__("current-encoder", dimensions=2, client=self)

    async def create(self, *, model, input, dimensions):
        # The alias stays fixed while a rollout changes the actual model.
        return SimpleNamespace(
            model=self.serving_model,
            data=[SimpleNamespace(index=index, embedding=[1.0, 0.0])
                  for index, _ in enumerate(input)],
        )


async def reproduce(folder):
    embedder = OfflineEndpoint()
    async with vm.MemoryStore(str(folder / "memory.db"), embedder) as store:
        first = await store.remember("The router lives in rack four.")
        embedder.serving_model = "encoder-v2"
        try:
            second = await store.remember("The invoices are paid on Fridays.")
        except vm.EmbeddingError as error:
            outcome = type(error).__name__
        else:
            outcome = (second.op, second.model_id)
        counts = (await store.stats())["by_model"]
    print("Expected: separate spaces for encoder-v1 and encoder-v2, and two adds")
    print(f"Got: {(first.op, first.model_id)} then {outcome}; spaces: {counts}")
    return outcome == ("update", first.model_id) and sum(counts.values()) == 1


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
