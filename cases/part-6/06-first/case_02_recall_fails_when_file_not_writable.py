"""recall raises sqlite3.OperationalError on a file it can read but not write."""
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


import sqlite3


async def go(d):
    path = os.path.join(d, "m.db")
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("The client pays invoices")
    other = sqlite3.connect(path)          # another program that is writing: reading stays possible
    other.execute("BEGIN IMMEDIATE")
    s = MemoryStore(path, HashingEmbedder())
    try:
        print("stats:", await s.stats(), "| get:", (await s.get(1))["text"])
        print("expected: recall returns the memory (documented errors: ValueError, EmbeddingError)")
        try:
            print("got:     ", [h.text for h in await s.recall("client invoices")])
            return 0
        except sqlite3.OperationalError as e:
            print("got:      sqlite3.OperationalError:", e)
            return 1
    finally:
        other.rollback(); other.close()
        await s.close()
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
