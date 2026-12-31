"""A call made after close(), while that close still waits for a write, must open the store again."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore

async def main(folder):
    started, go = asyncio.Event(), asyncio.Event()
    async def merger(old, new):
        started.set()
        await go.wait()
        return old + "; " + new
    class Slow(HashingEmbedder):          # a query takes a moment, as with any provider
        async def embed(self, texts, kind):
            if kind == "query":
                await go.wait()
                await asyncio.sleep(0.2)
            return await super().embed(texts, kind)
    s = MemoryStore(os.path.join(folder, "m.db"), Slow(), update_distance=0.05, merge_distance=0.6,
                    merger=merger)
    await s.remember("client pays invoices within thirty days")
    merge = asyncio.create_task(s.remember("client pays invoices within thirty days by bank transfer"))
    await started.wait()
    closing = asyncio.create_task(s.close())
    await asyncio.sleep(0.05)
    assert not closing.done()                      # close was called, and has not finished
    late = asyncio.create_task(s.recall("client pays invoices"))   # made AFTER close
    await asyncio.sleep(0.05)
    go.set()
    await merge
    await closing
    out = (await asyncio.gather(late, return_exceptions=True))[0]
    await s.close()
    return out

folder = tempfile.mkdtemp()
try:
    out = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
print("expected: the recall made after close() opens the store again and answers with 1 hit")
print(f"got:      {out!r}")
sys.exit(1 if isinstance(out, Exception) else 0)
