"""The invisible joiners that Persian and Bengali write INSIDE a word cut it in two, so two different words share a "word"."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import unicodedata
from vector_memory import HashingEmbedder, MemoryStore, OverlapReranker
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)

GO = "\u0645\u06cc\u200c\u0631\u0648\u0645"           # Persian "I go": one word, with U+200C inside
SAYS = "\u0645\u06cc\u200c\u06af\u0648\u06cc\u062f"   # Persian "says": one word, with U+200C inside
RAM = "\u09b0\u200d\u09cd\u09af\u09be\u09ae"          # Bengali "RAM": one word, with U+200D before a sign
RAM_CUT = "\u09b0 \u09af\u09be\u09ae"                 # two words, and the sign U+09CD is missing


async def merger(old, new):
    return old + " / " + new


async def main(folder):
    print("U+200C and U+200D are", unicodedata.category("\u200c"), unicodedata.category("\u200d"),
          "(format characters: neither spaces, Z*, nor punctuation, P*)")
    rerank = OverlapReranker().rerank
    english = (await rerank("go", ["says"]))[0]
    persian = (await rerank(GO, [SAYS]))[0]
    print(f"reranker, query 'go', document 'says': English {english}; Persian expected 0.0, got {persian}")
    bengali = (await rerank(RAM_CUT, [RAM]))[0]
    print(f"reranker, two other words against Bengali 'RAM': expected 0.0, got {bengali}")
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(256), update_distance=0.15,
                           merge_distance=0.60, merger=merger) as s:   # the demo's thresholds for this embedder
        await s.remember(GO)
        d = await s.remember(SAYS)
    print(f"store with the demo's thresholds: expected add at distance 1.0 (no word in common), "
          f"got {d.op} at {d.distance:.3f}")
    return persian != 0.0 or bengali != 0.0 or d.op != "add"


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
