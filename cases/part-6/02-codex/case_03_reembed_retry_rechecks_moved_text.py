"""A retry fails on a text whose vector was already migrated."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    def __init__(self, stamp, width, unavailable=()):
        self.model_id = stamp
        self.width = width
        self.unavailable = unavailable
        self.calls = []

    async def embed(self, texts, kind):
        self.calls.extend(texts)
        if any(text in self.unavailable for text in texts):
            raise RuntimeError("provider rejects this text")
        return [([1.0, 0.0] if text == "already moved" else [0.0, 1.0])
                + [0.0] * (self.width - 2) for text in texts]


async def reproduce(folder):
    path = str(folder / "partial.db")
    async with vm.MemoryStore(path, Embedder("shared", 2)) as store:
        await store.remember("already moved")
        await store.remember("remaining")
        try:
            await store.reembed(Embedder("shared", 3, {"remaining"}), batch=1)
        except vm.EmbeddingError:
            pass
        before = (await store.stats())["by_model"]
        retry = Embedder("shared", 3, {"already moved"})
        [available] = await retry.embed(["remaining"], vm.DOCUMENT)
        retry.calls.clear()
        try:
            result = await store.reembed(retry, batch=1)
        except vm.EmbeddingError:
            result = "EmbeddingError"
        after = (await store.stats())["by_model"]
    print(f"Before the retry: {before}")
    print(f"The remaining text still embeds with {len(available)} components")
    print("Expected: migrate one remaining row and end with {'shared': 2}")
    print(f"Got: {result}; requested texts: {retry.calls}; spaces: {after}")
    return result == "EmbeddingError" and retry.calls == ["already moved"] and before == after


if __name__ == "__main__":
    logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
