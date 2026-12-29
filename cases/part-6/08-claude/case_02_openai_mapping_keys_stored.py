"""OpenAIEmbedder turns a mapping (or bytes) into a list before the chain can refuse it: the keys are stored."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

import sqlite3, types
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder


class Client:   # stands in for the SDK client: a compatible endpoint that answers with something else than a list
    def __init__(self, embedding):
        self.embedding = embedding
        self.embeddings = self

    async def create(self, model, input, **extra):
        return types.SimpleNamespace(data=[types.SimpleNamespace(index=i, embedding=self.embedding)
                                           for i in range(len(input))])


class Direct:   # the control: the same answer from an embedder that does not convert it
    model_id = "m@native"

    def __init__(self, embedding):
        self.embedding = embedding

    async def embed(self, texts, kind):
        return [self.embedding for _ in texts]


async def attempt(folder, name, primary):
    path = os.path.join(folder, name + ".db")
    async with MemoryStore(path, EmbedderChain([primary, HashingEmbedder(64, name="backup")])) as s:
        d = await s.remember("The client pays invoices within 30 days.")
        e = await s.remember("The office cat is called Oliver.")
    db = sqlite3.connect(path)
    vector = np.frombuffer(db.execute("SELECT vector FROM memories").fetchone()[0], dtype=np.float32)
    db.close()
    return d, e, vector


async def go(folder):
    bad = 0
    for label, answer in (("mapping", {0: 0.9, 1: -0.3, 2: 0.1}), ("bytes", b"\x01\x02\x03")):
        d, _, _ = await attempt(folder, "direct" + label, Direct(answer))
        print(f"{label}, control embedder: {d.op} by {d.model_id}")
        d, e, vector = await attempt(folder, "openai" + label, OpenAIEmbedder("m", client=Client(answer)))
        print(f"{label}, OpenAIEmbedder: expected add by backup@64, got {d.op} by {d.model_id}, "
              f"vector {vector[:3].round(3).tolist()}; an unrelated second fact: {e.op} at {e.distance:.3f}")
        bad |= d.model_id != "backup@64"
    return int(bad)

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("exit", code)
sys.exit(code)
