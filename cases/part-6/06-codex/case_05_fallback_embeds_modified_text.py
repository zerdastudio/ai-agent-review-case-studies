"""A failed attempt can change the text sent to the fallback."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import DOCUMENT, EmbedderChain, HashingEmbedder, MemoryStore

logging.getLogger("vector_memory").disabled = True


class PrefixingProvider:
    model_id = "prefixing@256"

    async def embed(self, texts, kind):
        if kind == DOCUMENT:
            # This provider formats document requests before contacting its backend.
            texts[:] = [f"document archive indexing metadata: {text}" for text in texts]
        raise ConnectionError("provider unavailable")


async def run(folder):
    text = "Falcons migrate south"
    fallback = HashingEmbedder()
    chain = EmbedderChain([PrefixingProvider(), fallback])
    async with MemoryStore(str(folder / "fallback.db"), chain) as store:
        mid = (await store.remember(text)).memory_id
        [actual] = await store.recall(text)
        row = await store.get(mid)

    async with MemoryStore(str(folder / "direct.db"), fallback) as control:
        await control.remember(text)
        [expected] = await control.recall(text)

    print(f"Expected fallback to embed {text!r} just as it does on its own.")
    print(f"Expected distance: {expected.distance:.6f}")
    print(f"Got text {row['text']!r}, model {row['model_id']!r}, distance {actual.distance:.6f}")
    return int(row["text"] == text and actual.distance > expected.distance + 0.01)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
