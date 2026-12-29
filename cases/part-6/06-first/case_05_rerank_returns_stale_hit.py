"""After a rerank, a hit reinforced meanwhile comes back with the confidence it had before."""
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


class Slow:
    def __init__(self, act): self.act = act
    async def rerank(self, q, docs):
        await self.act()
        return [1.0] * len(docs)


async def go(d):
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder(), reinforce=.3) as s:
        await s.remember("The client pays invoices", confidence=.5)
        [hit] = await s.recall("client invoices", reranker=Slow(lambda: s.remember("The client pays invoices")))
        row = await s.get(1)
        print("expected confidence (in the file):", row["confidence"], "\ngot in the hit:                   ", hit.confidence)
        return 1 if hit.confidence != row["confidence"] else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
