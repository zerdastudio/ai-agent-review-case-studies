import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table, and fails for a text it does not know."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


import struct


class Raw:
    """Gives each vector as the raw float32 bytes of the reply, in a memoryview."""
    model_id = "raw@2"
    def __init__(self, wrap): self.wrap = wrap
    async def embed(self, texts, kind):
        return [self.wrap(struct.pack("<2f", *{"a": (1.0, 0.0), "b": (-1.0, 0.0)}[t])) for t in texts]


async def go(wrap, name):
    chain = EmbedderChain([Raw(wrap), Table({"a": [1.0, 0.0], "b": [-1.0, 0.0]}, "backup@2")])
    async with MemoryStore(os.path.join(TMP, name), chain) as s:
        got = [await s.remember("a"), await s.remember("b")]
        return [(d.op, d.model_id, d.distance) for d in got], (await s.stats())["active"]

as_bytes, as_view = asyncio.run(go(bytes, "1.db")), asyncio.run(go(memoryview, "2.db"))
print("the same reply as bytes:     ", as_bytes)
print("expected: a buffer of bytes is not a list of numbers either: the backup answers, two opposite memories")
print("got:                         ", as_view)
finish(as_bytes[0][0][1] == "backup@2" and as_view[0][0][1] == "raw@2")
