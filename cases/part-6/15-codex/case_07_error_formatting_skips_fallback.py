import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class BadDiagnostic(ConnectionError):
    def __str__(self):
        raise ValueError("the provider's error could not be formatted")


class Unavailable:
    model_id = "offline-primary@2"

    async def embed(self, texts, kind):
        raise BadDiagnostic()


async def reproduce(folder):
    backup = vm.HashingEmbedder()
    text = "monthly electricity bill"
    chain = vm.EmbedderChain([Unavailable(), backup])
    async with vm.MemoryStore(folder / "memory.db", backup) as control:
        original = await control.remember(text)
        print("Control, backup alone:", original.op, original.model_id)
    async with vm.MemoryStore(folder / "chain.db", chain) as store:
        print("Expected: add with", backup.model_id)
        try:
            decision = await store.remember(text)
        except ValueError as error:
            print("Got:", type(error).__name__, error)
            print("Active memories:", (await store.stats())["active"])
            return str(error) == "the provider's error could not be formatted"
        print("Got:", decision.op, decision.model_id)
        return decision.model_id != backup.model_id


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
