import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class PrefixThenDown:
    """Adds the prefix its model wants, in the list it was given, and then its provider is down."""
    model_id = "primary@64"

    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "represent this sentence for searching relevant passages: " + t
        raise ConnectionError("unreachable")


async def main(folder):
    path, backup = os.path.join(folder, "m.db"), HashingEmbedder(256)
    async with MemoryStore(path, backup) as s:
        await s.remember("invoices paid monthly")
    async with MemoryStore(path, EmbedderChain([PrefixThenDown(), backup])) as s:
        d = await s.remember("invoices paid monthly")
        stats = await s.stats()
    print("the same text, embedded by the same backup: expected update at distance 0")
    print(f"got: {d.op} at distance {d.distance:.3f}; {stats}")
    return d.op != "update"

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
