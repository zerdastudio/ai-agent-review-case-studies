"""open() called while a close() still waits for a merge returns at once, and the store ends closed."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import MemoryStore, StoreClosed

class Table:
    model_id = "table@2"
    async def embed(self, texts, kind):
        return [{"a": [1.0, 0.0], "b": [0.8, 0.6]}[t] for t in texts]

async def go(folder):
    merging, answer = asyncio.Event(), asyncio.Event()
    async def merger(old, new):
        merging.set()
        await answer.wait()
        return "a"
    s = MemoryStore(os.path.join(folder, "m.db"), Table(), merger=merger)
    await s.remember("a")
    merge = asyncio.create_task(s.remember("b"))
    await merging.wait()
    close = asyncio.create_task(s.close())
    await asyncio.sleep(0.05)                 # the close waits for the merge
    await s.open()                            # made after close, which has not finished
    forget = asyncio.create_task(s.forget(1))  # made after that open
    await asyncio.sleep(0.05)
    answer.set()
    await asyncio.gather(merge, close)
    try:
        await forget
        got = "done"
    except StoreClosed as e:
        got = f"StoreClosed: {e}"
    status = (await s.get(1))["status"]
    await s.close()
    return got, status

folder = tempfile.mkdtemp()
try:
    got, status = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("expected: open() and forget(1), made after close(), open the store again: done, memory 1 forgotten")
print(f"got: forget -> {got}; memory 1 is {status}")
sys.exit(status != "forgotten")
