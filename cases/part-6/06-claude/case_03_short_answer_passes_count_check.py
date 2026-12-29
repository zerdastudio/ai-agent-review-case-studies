"""The chain counts the vectors against a list the embedder can change: a short answer passes, and memories stay behind."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import *


class Truncates:
    """Accepts two texts at most, and cuts the list it was given."""
    model_id = "new"
    async def embed(self, texts, kind):
        del texts[2:]
        return [[1., float(len(t))] for t in texts]


class Short(Truncates):
    """The same short answer, without touching the list."""
    async def embed(self, texts, kind): return [[1., float(len(t))] for t in texts[:2]]


async def go(d):
    async def run(name, embedder):
        async with MemoryStore(os.path.join(d, name), HashingEmbedder()) as s:
            for t in ("alpha", "bravo", "charlie"): await s.remember(t)
            try:
                r = f"returned {await s.reembed(embedder)}"
            except EmbeddingError as e:
                r = f"EmbeddingError: {e}"
            return r, (await s.stats())["by_model"]
    print("2 vectors for 3 texts, list untouched:", await run("a.db", Short()))
    r, spaces = await run("b.db", Truncates())
    print("expected: EmbeddingError again (2 vectors for 3 texts), or all 3 in the space 'new'")
    print("got:     ", r, spaces)
    return 1 if r.startswith("returned") and spaces != {"new": 3} else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
