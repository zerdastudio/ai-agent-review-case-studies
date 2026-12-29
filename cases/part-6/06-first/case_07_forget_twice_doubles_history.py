"""Forgetting a forgotten memory writes its text in the history again."""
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


async def go(d):
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder()) as s:
        await s.remember("The client pays invoices")
        await s.forget(1, "first")
        await s.forget(1, "second")
        h = await s.history(1)
        print("expected: 1 entry, for the one text and the one change\ngot:     ", len(h), [(x["text"], x["reason"]) for x in h])
        return 1 if len(h) != 1 else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
