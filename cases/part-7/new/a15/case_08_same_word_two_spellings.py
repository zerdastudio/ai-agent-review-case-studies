"""The same words in composed (NFC) and decomposed (NFD) Unicode: HashingEmbedder and OverlapReranker see others."""
import asyncio
import logging
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from vector_memory import HashingEmbedder, MemoryStore
from vector_memory.rerank import OverlapReranker

logging.disable(logging.CRITICAL)
NFC = unicodedata.normalize("NFC", "café crème brûlée")
NFD = unicodedata.normalize("NFD", NFC)


async def main(folder):
    async with MemoryStore(folder + "/m.db", HashingEmbedder()) as s:
        await s.remember(NFC)
        again = await s.remember(NFD)
    score = (await OverlapReranker().rerank(NFD, [NFC]))[0]
    print("the two texts are canonically equivalent:", unicodedata.normalize("NFC", NFD) == NFC)
    print("expected: update, distance near 0; share of query words found 1.0")
    print(f"got:      {again.op}, distance {again.distance:.3f}; share of query words found {score}")
    return again.op != "update" or score != 1.0


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
