"""OpenAIEmbedder turns a mapping into the list of its keys, and the store keeps the keys as the vector."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import sqlite3
from types import SimpleNamespace as NS
import numpy as np
from vector_memory import *


class Client:
    """A stand-in for the SDK's client (`client=`): the endpoint gives each vector as {position: value}."""
    def __init__(self): self.embeddings = self
    async def create(self, model, input, **kw):
        vec = {"The client pays invoices": [.9, .1, 0.], "Deploys are frozen on Fridays": [0., .1, .9]}
        return NS(data=[NS(index=i, embedding=dict(enumerate(vec[t]))) for i, t in enumerate(input)])


class Direct:
    """The same reply from an embedder of one's own: the chain refuses it."""
    model_id = "direct"
    async def embed(self, texts, kind): return [{0: .9, 1: .1, 2: 0.} for _ in texts]


async def go(d):
    try:
        await EmbedderChain([Direct()]).embed(["x"]); print("a mapping from an own embedder: accepted")
    except EmbeddingError as e:
        print("a mapping from an own embedder: refused,", e)
    path = os.path.join(d, "m.db")
    print("expected: the backup answers, and the two unrelated facts are both added")
    async with MemoryStore(path, EmbedderChain([OpenAIEmbedder("m", client=Client()), HashingEmbedder()])) as s:
        await s.remember("The client pays invoices")
        x = await s.remember("Deploys are frozen on Fridays")
        st = await s.stats()
    c = sqlite3.connect(path)
    v = np.frombuffer(c.execute("SELECT vector FROM memories WHERE id = 1").fetchone()[0], dtype=np.float32)
    c.close()
    print(f"got:      {x.op} at distance {x.distance}, text kept: {x.text!r}, {st}, first vector {v[:3]}")
    return 1 if x.model_id == "m@native" and x.op == "update" else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
