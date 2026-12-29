"""A recall that asks its question just before a reembed changes the size of its stamp fails, though its answer fits the file."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

class E:
    model_id = "model@native"
    def __init__(self, size): self.size, self.asked, self.go = size, asyncio.Event(), asyncio.Event()
    async def embed(self, texts, kind):
        if kind == "query":
            self.asked.set(); await self.go.wait()
        return [[1.0] * self.size for _ in texts]

async def main(tmp):
    path = os.path.join(tmp, "m.db")
    async with MemoryStore(path, E(3)) as old:              # a backup wrote first under the primary's stamp
        await old.remember("The client pays invoices within 30 days.")
    primary = E(4)
    async with MemoryStore(path, primary) as m:
        call = asyncio.create_task(m.recall("When does the client pay?"))
        await primary.asked.wait()
        print("reembed with the primary, while recall waits for its vector:", await m.reembed(primary), "moved")
        print("the file now:", (await m.stats())["by_model"], "of 4 numbers; the query vector has 4 numbers too")
        primary.go.set()
        print("expected: the memory (it is in the space of the query)")
        try:
            print("got     :", [h.text for h in await call]); bad = False
        except EmbeddingError as e:
            print("got     : EmbeddingError:", e); bad = True
        print("the same call again:", [h.text for h in await m.recall("When does the client pay?")])
    return bad

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
