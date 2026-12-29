"""Canonically equivalent spellings of a word get zero lexical overlap."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, OverlapReranker


async def run(folder):
    query = "café"
    source = folder / "document.txt"
    source.write_text(unicodedata.normalize("NFD", query), encoding="utf-8")
    document = source.read_text(encoding="utf-8")
    assert query != document and unicodedata.normalize("NFC", document) == query
    [control, score] = await OverlapReranker().rerank(query, [query, document])
    embedder = HashingEmbedder()
    a, b = await embedder.embed([query, document], "document")
    print("Expected overlap 1.0 and equal vectors for the same word in NFC and NFD.")
    print(f"Got NFC control {control}, NFD overlap {score}, equal vectors {a == b}.")
    return score != 1.0 or a != b


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder)))
finally:
    shutil.rmtree(folder)
