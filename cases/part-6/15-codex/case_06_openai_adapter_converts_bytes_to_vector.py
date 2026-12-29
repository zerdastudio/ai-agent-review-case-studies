import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class OfflineProvider:
    model_id = "offline@native"

    async def embed(self, texts, kind):
        # A provider sent an encoded payload where a vector was required.
        return [b"01" for _ in texts]


class OfflineClient:
    def __init__(self, provider):
        self.provider = provider
        self.embeddings = self

    async def create(self, *, model, input):
        vectors = await self.provider.embed(input, vm.DOCUMENT)
        return SimpleNamespace(
            data=[SimpleNamespace(index=i, embedding=vector) for i, vector in enumerate(vectors)]
        )


async def reproduce(folder):
    provider = OfflineProvider()
    backup = vm.HashingEmbedder(256)
    texts = ("a garden bench", "monthly electricity bill")
    control = vm.EmbedderChain([provider, backup])
    async with vm.MemoryStore(folder / "control.db", control) as store:
        control_results = [(decision.op, decision.model_id)
                           for decision in [await store.remember(text) for text in texts]]
    print("Control, same provider reply passed directly to the chain:", control_results)

    adapter = vm.OpenAIEmbedder("offline", client=OfflineClient(provider))
    chain = vm.EmbedderChain([adapter, backup])
    async with vm.MemoryStore(folder / "memory.db", chain) as store:
        first = await store.remember(texts[0])
        second = await store.remember(texts[1])
        print("Expected: both unrelated facts added by the backup", backup.model_id)
        print("Got:", [(decision.op, decision.model_id) for decision in (first, second)])
        print("Active memories:", (await store.stats())["active"])
        return control_results == [(vm.ADD, backup.model_id)] * len(texts) and (
            first.model_id != backup.model_id or second.op != vm.ADD
        )


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
