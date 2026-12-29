import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.getLogger("vector_memory").addHandler(logging.NullHandler())

OLD = "Ticket 123: Invoice approved"
NEW = "Ticket 123: Database restore failed"


class Primary:
    model_id = "short-context@8"

    async def embed(self, texts, kind):
        # The primary prepares a short input for its own endpoint, which then fails.
        texts[:] = [text[:11] for text in texts]
        raise ConnectionError("primary unavailable")


async def test_store(path, embedder):
    async with MemoryStore(str(path), embedder) as store:
        await store.remember(OLD)
        decision = await store.remember(NEW)
        return decision.op, (await store.stats())["active"]


async def run(folder):
    backup = HashingEmbedder(256, name="backup")
    control = await test_store(folder / "control.db", backup)
    result = await test_store(folder / "fallback.db", EmbedderChain([Primary(), backup]))
    print(f"expected (backup given the original texts directly): {control}")
    print(f"got (same backup reached through the chain): {result}")
    return control == ("add", 2) and result == ("update", 1)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder))))
    finally:
        shutil.rmtree(folder)
