"""The toy embedder cuts a word at a zero-width (non-)joiner, which is neither a space nor punctuation."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, OverlapReranker


def main(folder):
    word, two = "\u0645\u06cc\u200c\u0631\u0648\u0645", "\u0645\u06cc \u0631\u0648\u0645"   # Persian "I go", one word
    async def go():
        a, b = await HashingEmbedder(256).embed([word, two], "document")
        [score] = await OverlapReranker().rerank(word, ["\u0645\u06cc"])
        return a, b, score
    a, b, score = asyncio.run(go())
    print("expected: one word, one number that is not zero in its vector; score 0.0 against its first syllable")
    print("got:", sum(1 for x in a if x), "numbers; same vector as two words with a space:", a == b, "; score:", score)
    return sum(1 for x in a if x) == 2 and a == b and score == 0.5


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
