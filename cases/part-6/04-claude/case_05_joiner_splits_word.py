import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import HashingEmbedder, MemoryStore, OverlapReranker

# U+200C (zero width non-joiner) is a letter-shaping sign inside Persian words: neither a space nor punctuation.
async def go(tmp):
    word, two = "\u0645\u06cc\u200c\u0631\u0648\u0645", "\u0645\u06cc \u0631\u0648\u0645"
    async with MemoryStore(f"{tmp}/m.db", HashingEmbedder()) as s:
        await s.remember(two)
        d = await s.remember(word)
    [score] = await OverlapReranker().rerank("\u0631\u0648\u0645", [word])
    print("U+200C is a space:", "\u200c".isspace(), "| one word for str.split:", len(word.split()) == 1)
    print("expected: the one word is not the same as two words, and does not contain the second one as a word (score 0)")
    print("got:", d.op, "at distance", round(d.distance, 6), "| score", score)
    return d.op == "update" and score == 1.0

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
