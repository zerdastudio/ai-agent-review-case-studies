"""Canonically equivalent spellings of a word fail to match in both offline toys."""
import asyncio
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore, OverlapReranker


async def exercise(folder):
    precomposed = "café"
    decomposed = unicodedata.normalize("NFD", precomposed)
    assert unicodedata.normalize("NFC", decomposed) == precomposed

    async with MemoryStore(str(folder / "memory.db"), HashingEmbedder()) as store:
        await store.remember(precomposed)
        decision = await store.remember(decomposed)
        [score] = await OverlapReranker().rerank(precomposed, [decomposed])
    print("Expected: identical Unicode word, distance 0.0, update, overlap 1.0")
    print(f"Got: distance {decision.distance}, {decision.op}, overlap {score}")
    return decision.op == "add" and decision.distance == 1.0 and score == 0.0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
