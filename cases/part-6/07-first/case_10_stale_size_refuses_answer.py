"""An answer is refused for a size its stamp no longer has in the store: the size read before the question is stale."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, MemoryStore
logging.disable(logging.CRITICAL)

class E:
    model_id = "model@native"
    def __init__(self): self.size, self.asked, self.answer = 3, asyncio.Event(), asyncio.Event(); self.answer.set()
    async def embed(self, texts, kind):
        self.asked.set(); await self.answer.wait()
        return [[1.0] * self.size for _ in texts]

async def main(tmp):
    e = E()
    async with MemoryStore(os.path.join(tmp, "m.db"), e) as m:
        await m.remember("written by a backup with 3 numbers")
        e.size = 4; e.asked.clear(); e.answer.clear()
        call = asyncio.create_task(m.remember("a new fact"))
        await e.asked.wait()
        await m.forget(1)                                  # finished before the embedder answers
        print("before the answer, active memories per space:", (await m.stats())["by_model"])
        e.answer.set()
        print("expected: the memory is added (no active memory has another size)")
        try:
            print("got     :", (await call).op); return False
        except EmbeddingError as err:
            print("got     : EmbeddingError:", err)
        print("the same call again:", (await m.remember("a new fact")).op)
        return True
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
