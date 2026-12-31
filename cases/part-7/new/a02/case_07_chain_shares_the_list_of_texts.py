import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Batching:
    """Takes its texts off the list one at a time, and loses the connection after the first."""
    model_id = "batching@8"

    async def embed(self, texts, kind):
        texts.pop(0)
        raise ConnectionError("provider unreachable")


async def go(folder):
    backup = HashingEmbedder(8)
    texts = ["metric units", "frozen deploys", "paid invoices"]
    right = await backup.embed(list(texts), "document")
    got, stamp = await EmbedderChain([Batching(), backup]).embed(list(texts))
    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([Batching(), backup])) as s:
        try:
            told = (await s.remember("metric units")).op
        except Exception as e:
            told = repr(e)
    return right, got, stamp, told


folder = tempfile.mkdtemp()
try:
    right, got, stamp, told = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("expected: the backup answers with 3 vectors for 3 texts, and remember says add")
print(f"got:      {stamp}, {len(got)} vectors; the first is the one of the first text: {got[:1] == right[:1]}; "
      f"remember: {told}")
sys.exit(1 if got != right or told != "add" else 0)
