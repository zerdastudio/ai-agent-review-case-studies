import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, OverlapReranker


async def go():
    # One Kannada letter group, ra + ZWJ + virama + ya: the virama (a sign) comes after an invisible joiner.
    # And one Persian word with a zero-width non-joiner inside: no space, no punctuation.
    sign, no_sign = "\u0cb0\u200d\u0ccd\u0caf", "\u0cb0\u200d\u0caf"
    a, b = await HashingEmbedder().embed([sign, no_sign], "document")
    print("two words that differ in one sign: expected different vectors, got", "the same" if a == b else "different")
    word, half = "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645", "\u062e\u0648\u0627\u0647\u0645"
    [score] = await OverlapReranker().rerank(half, [word])
    print("half of a word, searched in a text that has only the whole word: expected score 0.0, got", score)
    return 1 if a == b or score else 0

sys.exit(asyncio.run(go()))
