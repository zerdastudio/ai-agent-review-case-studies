"""A recall made after close(), while that close has not finished, must open the store again."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed

class Slow(HashingEmbedder):
    async def embed(self, texts, kind):
        if kind == "query":
            await asyncio.sleep(0.3)      # an ordinary network call
        return await super().embed(texts, kind)

async def go(d):
    gate, merging = asyncio.Event(), asyncio.Event()
    async def merger(old, new):
        merging.set()
        await gate.wait()
        return old + " " + new
    s = MemoryStore(os.path.join(d, "m.db"), Slow(), update_distance=0.05, merge_distance=0.9, merger=merger)
    await s.remember("red green blue")
    write = asyncio.create_task(s.remember("red green yellow"))
    await merging.wait()
    closing = asyncio.create_task(s.close())
    await asyncio.sleep(0.05)
    assert not closing.done()
    call = asyncio.create_task(s.recall("red green"))     # made after close, which has not finished
    await asyncio.sleep(0.05)
    gate.set()
    await write
    await closing
    try:
        got = await call
    except StoreClosed as e:
        got = e
    await s.close()
    return got

d = tempfile.mkdtemp()
try:
    got = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: the recall opens the store again and returns the memory")
print("got:", repr(got))
sys.exit(1 if isinstance(got, StoreClosed) else 0)
