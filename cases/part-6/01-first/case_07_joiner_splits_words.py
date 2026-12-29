"""The toy tokenizer cuts a word at the invisible joiners (ZWNJ, ZWJ) that Persian, Sinhala... write inside a word."""
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, OverlapReranker

bad = 0
for name, word, first in (("Persian 'I want', with ZWNJ", "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645", "\u0645\u06cc"),
                          ("Sinhala 'Sri', with ZWJ", "\u0dc1\u0dca\u200d\u0dbb\u0dd3", "\u0dc1\u0dca")):
    one, two = asyncio.run(HashingEmbedder().embed([word, word.replace("\u200c", " ").replace("\u200d", " ")], "document"))
    [score] = asyncio.run(OverlapReranker().rerank(word, [first]))
    print(f"{name}: one word, no space or punctuation inside; nonzero buckets expected 1, got {sum(map(bool, one))}; "
          f"same vector as two words: {one == two}; overlap with its first letters alone: expected 0.0, got {score}")
    bad |= sum(map(bool, one)) != 1 or score != 0.0
sys.exit(1 if bad else 0)
