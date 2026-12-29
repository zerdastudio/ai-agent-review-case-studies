"""A memory merged in its own space, then moved by a reembed, during a rerank is left out of recall."""
import asyncio, logging, math, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.disable(logging.CRITICAL)
warnings.simplefilter("ignore")


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class During:
    def __init__(self, *actions):
        self.actions = actions

    async def rerank(self, query, documents):
        for action in self.actions:
            await action()
        return [0.0] * len(documents)


async def go(path):
    table = {"base": [1.0, 0.0], "similar": [0.8, 0.6], "merged": [0.95, 0.31]}

    async def merger(old, new):
        return "merged"
    got = {}
    for name in ("merge", "reembed", "merge + reembed"):
        async with MemoryStore(path + name, Table(table), merger=merger) as s:
            await s.remember("base")
            stamps = []

            async def merge():
                stamps.append((await s.remember("similar")).model_id)
            actions = {"merge": [merge], "reembed": [lambda: s.reembed(HashingEmbedder(8))]}
            hits = await s.recall("base", reranker=During(*[a for n in name.split(" + ") for a in actions[n]]))
            got[name] = [h.text for h in hits]
            print(f"during the rerank: {name}; stamp after the merge: {stamps}; active: {(await s.stats())['active']}; "
                  f"hits: {got[name]}")
    print("expected for merge + reembed: ['merged'], since the merge did not move it to another space")
    return got["merge"] == ["merged"] and got["reembed"] == ["base"] and got["merge + reembed"] == []


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
