"""A failed primary's provider-specific prefix leaks into the fallback's request."""
import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)

FACTS = ("zebra habitat", "invoice schedule")


class FailedProvider:
    model_id = "prefixed@native"

    async def embed(self, texts, kind):
        # This provider prefixes its inputs before attempting the request.
        for i, text in enumerate(texts):
            texts[i] = "passage " * 10 + text
        raise ConnectionError("provider unavailable")


async def exercise(folder):
    fallback = HashingEmbedder()
    chain = EmbedderChain([FailedProvider(), fallback])

    async def write(path, embedder):
        async with MemoryStore(str(path), embedder) as store:
            decisions = [await store.remember(fact) for fact in FACTS]
            return [d.op for d in decisions], (await store.stats())["active"]

    expected = await write(folder / "fallback.db", fallback)
    actual = await write(folder / "chain.db", chain)
    print(f"Expected (fallback embeds the original texts): {expected}")
    print(f"Got after the primary failed: {actual}")
    return expected == (["add", "add"], 2) and actual == (["add", "update"], 1)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
