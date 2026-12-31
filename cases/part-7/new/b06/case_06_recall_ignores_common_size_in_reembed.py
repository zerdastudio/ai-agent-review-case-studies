"""During a reembed of this store, a query on a chain with a fallback does not ask for the most common size first."""
import asyncio
import logging
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, MemoryStore  # noqa: E402

logging.disable(logging.CRITICAL)
N = 10


class Same:
    """One stamp, vectors of `size` numbers. Stops at call number `stop`, until `go_on`."""
    model_id = "same"

    def __init__(self, size, stop=None):
        self.size, self.stop, self.calls = size, stop, 0
        self.reached, self.go_on = asyncio.Event(), asyncio.Event()

    async def embed(self, texts, kind):
        self.calls += 1
        if self.calls == self.stop:
            self.reached.set()
            await self.go_on.wait()
        return [[1.0, float(sum(t.encode()) % 97)] + [0.5] * (self.size - 2) for t in texts]


async def main(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, Same(3), update_distance=0.0, merge_distance=1e-9) as s:
        for i in range(N):
            await s.remember(f"fact {i}")
        chain = EmbedderChain([Same(3), Same(4)])   # the primary gives the old size, its fallback the new one
        s.chain = chain
        new = Same(4, stop=N + 1)                   # call 1 learns the size, then one memory per call
        moving = asyncio.create_task(s.reembed(new, batch=1))
        await asyncio.wait_for(new.reached.wait(), 10)      # the last memory is waiting
        async with MemoryStore(path, chain) as other:
            sizes = (await other.stats())["by_model"]
            there = len(await other.recall("fact 1", k=N))
        here = len(await s.recall("fact 1", k=N))
        new.go_on.set()
        await moving
    return sizes, there, here


folder = tempfile.mkdtemp()
try:
    sizes, there, here = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
most = max(sizes.values())
print(f"in the file during the reembed: {sizes}")
print(f"another store on this file, same chain, same query: {there} memories")
print(f"expected: {most} memories, those of the most common size")
print(f"got:      {here}")
bad = here != most
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
