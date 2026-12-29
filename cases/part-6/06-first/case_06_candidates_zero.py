"""candidates=0 gives the reranker 3k memories instead of k."""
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


class Count:
    async def rerank(self, q, docs):
        self.n = len(docs)
        return [float(i) for i in range(len(docs))]


async def go(d):
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder(), update_distance=0, merge_distance=1e-9) as s:
        for w in ("alpha", "alpha beta", "alpha beta gamma", "alpha beta gamma delta"): await s.remember(w)
        seen = {}
        for c in (-1, 0, 1):
            r = Count()
            [hit] = await s.recall("alpha", k=1, reranker=r, candidates=c)
            seen[c] = (r.n, hit.text)
        print("expected: 1 memory reranked for candidates -1, 0 and 1 (k=1)\ngot:     ", seen)
        return 1 if seen[0][0] != 1 else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
