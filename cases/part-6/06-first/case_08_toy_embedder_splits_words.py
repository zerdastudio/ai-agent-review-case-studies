"""The toy embedder splits a word at a zero-width joiner, so two words that share no word look related."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import math
import numpy as np
from vector_memory import *


class Table:
    """A small offline embedder: text -> vector."""
    def __init__(self, table, model_id): self.table, self.model_id = table, model_id
    async def embed(self, texts, kind): return [list(self.table[t]) for t in texts]


def at(d):   # a unit vector at cosine distance d from [1, 0]
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


async def one(d, name, a, b):
    async with MemoryStore(os.path.join(d, name), HashingEmbedder(4096), update_distance=.15, merge_distance=.6) as s:
        await s.remember(a)
        return (await s.remember(b)).distance


async def go(d):
    # Persian "I go" / "I eat": one word each, written with U+200C inside, which is neither a space nor punctuation
    zw = await one(d, "a.db", "\u0645\u06cc\u200c\u0631\u0648\u0645", "\u0645\u06cc\u200c\u062e\u0648\u0631\u0645")
    plain = await one(d, "b.db", "\u0645\u06cc\u0631\u0648\u0645", "\u0645\u06cc\u062e\u0648\u0631\u0645")
    print(f"the same two words without U+200C: distance {plain:.3f}")
    print(f"expected: 1.000 (one word each, and not the same one)\ngot:      {zw:.3f}")
    return 1 if zw < .99 <= plain else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
