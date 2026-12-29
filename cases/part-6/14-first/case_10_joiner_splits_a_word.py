import asyncio, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, OverlapReranker

# Sinhala "sri": one word, with the zero-width joiner (U+200D) its spelling requires. No space, no punctuation in it.
word = "\u0dc1\u0dca\u200d\u0dbb\u0dd3"
halves = word.replace("\u200d", " ")

async def go():
    a, b = await HashingEmbedder(4096).embed([word, halves], "document")
    [score] = await OverlapReranker().rerank(halves.split()[0], [word])
    print("expected: the word and its two halves are different texts for the toy embedder; half a word is not a match")
    print("got     : same vector:", a == b, "| numbers set for one word:", sum(x != 0 for x in a), "| score of the first half alone:", score)
    return a == b

sys.exit(1 if asyncio.run(go()) else 0)
