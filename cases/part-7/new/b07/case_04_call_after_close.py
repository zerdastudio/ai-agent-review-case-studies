"""A recall made after close(), while that close has not finished, gets StoreClosed instead of opening the store."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


class Slow(HashingEmbedder):
    async def embed(self, texts, kind):
        if kind == "query":
            await asyncio.sleep(0.3)      # as any network call
        return await super().embed(texts, kind)


async def main(folder):
    gate, merging = asyncio.Event(), asyncio.Event()

    async def merger(old, new):
        merging.set()
        await gate.wait()
        return old + " " + new
    s = MemoryStore(os.path.join(folder, "m.db"), Slow(), update_distance=0.01, merge_distance=0.9, merger=merger)
    await s.remember("alpha beta")
    merge = asyncio.create_task(s.remember("alpha gamma"))
    await merging.wait()
    closing = asyncio.create_task(s.close())       # called, and waiting for the merge
    await asyncio.sleep(0.05)
    assert not closing.done()
    late = asyncio.create_task(s.recall("alpha"))  # made after close
    await asyncio.sleep(0.05)
    gate.set()
    await merge
    await closing
    print("expected: the recall made after close opens the store again and returns 1 hit")
    try:
        print("got:", await late)
        return False
    except StoreClosed as e:
        print("got: StoreClosed:", e)
        return True
    finally:
        await s.close()

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
