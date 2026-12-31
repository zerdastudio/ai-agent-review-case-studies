import asyncio, os, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "m.db")


class Table:
    """A small embedder: the vectors it is told to give, by text."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class Prefixing:
    """Puts its model's prefix on the texts (as E5 models want), then its provider is down."""
    model_id = "e5@64"

    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "passage: " + t
        raise ConnectionError("down")


async def go():
    backup = HashingEmbedder(64)
    fact = "client pays invoices"
    async with MemoryStore(db, EmbedderChain([Prefixing(), backup])) as s:
        await s.remember(fact)
    async with MemoryStore(db, backup) as s:
        [hit] = await s.recall(fact)
    print("expected: the backup's vector describes the stored text: distance 0 from the same text")
    print(f"got: distance {hit.distance:.3f} from {hit.text!r}")
    return hit.distance > 1e-3


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
