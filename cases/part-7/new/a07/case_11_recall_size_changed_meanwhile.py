"""While a query waits for the primary, a backup under the same stamp writes the first memory, with another size.
`recall` must refuse the primary's size (as `remember` does, by asking again), not search a space that is empty."""
import asyncio
import logging
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore  # noqa: E402

logging.disable(logging.CRITICAL)


class Named:
    """The library's HashingEmbedder under the stamp "m". The primary is slow for a query, and down for one write."""
    model_id = "m"

    def __init__(self, dims, primary):
        self.inner, self.primary = HashingEmbedder(dims), primary

    async def embed(self, texts, kind):
        if self.primary and kind == "query":
            await asyncio.sleep(0.3)
        elif self.primary:
            raise ConnectionError("down for a moment")
        return await self.inner.embed(texts, kind)


async def main(folder):
    chain = EmbedderChain([Named(64, True), Named(32, False)])
    async with MemoryStore(os.path.join(folder, "m.db"), chain) as memory:
        asking = asyncio.create_task(memory.recall("client pays"))
        await asyncio.sleep(0.1)
        await memory.remember("the client pays in 30 days")     # done before the query's vector arrives
        during = [h.text for h in await asking]
        after = [h.text for h in await memory.recall("client pays")]
        return during, after, await memory.stats()


folder = tempfile.mkdtemp()
try:
    during, after, stats = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print(f"in the file before the query was embedded: {stats}")
print(f"expected: the 64-number answer is refused, the chain goes on, and recall finds {after} (as the next one does)")
print(f"got: {during}")
bad = during != after and after == ["the client pays in 30 days"]
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
