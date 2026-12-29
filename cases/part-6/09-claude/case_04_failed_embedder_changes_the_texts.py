"""What a failed embedder did to its list of texts reaches the next one: the backup's vector is of another text."""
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


class Prefixing:
    """Adds the prefix its model wants, in the list it was given, then its provider fails."""
    model_id = "primary"

    async def embed(self, texts, kind):
        for i, text in enumerate(texts):
            texts[i] = f"{kind} passage: {text}"
        raise ConnectionError("provider down")


class Draining:
    """Takes the texts out of its list as it sends them, then its provider fails."""
    model_id = "primary"

    async def embed(self, texts, kind):
        while texts:
            texts.pop()
        raise ConnectionError("provider down")


async def go(path):
    backup, text = HashingEmbedder(256), "Deploys are frozen on Fridays"
    async with MemoryStore(path, EmbedderChain([Prefixing(), backup])) as s:
        first = await s.remember(text)
    async with MemoryStore(path, backup) as s:
        again = await s.remember(text)
    print("stored through the fallback:", first.op, first.model_id, repr(first.text))
    print("same text, same model, again: expected update at distance 0.000; got", again.op, f"at {again.distance:.3f}")
    async with MemoryStore(path + "2", EmbedderChain([Draining(), backup])) as s:
        try:
            other = (await s.remember(text)).op
        except Exception as e:
            other = f"{type(e).__name__}: {e}"
    print("primary that empties its list: expected add by the backup (or EmbeddingError); got", other)
    return again.op != "update" or other != "add"


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
