import asyncio, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, MemoryStore
from vector_memory.calibrate import calibrate


class Table:
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(folder, expected, got, defect):
    shutil.rmtree(folder, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "ok")
    raise SystemExit(1 if defect else 0)


# close() waits for a merge. A recall made after that close must open the store again, not get StoreClosed.
folder = tempfile.mkdtemp()
TABLE = {"base": [1.0, 0.0], "similar": [0.8, 0.6], "merged": [0.9, 0.3]}


async def go():
    gate, in_merger = asyncio.Event(), asyncio.Event()

    async def merger(old, new):
        in_merger.set()
        await gate.wait()
        return "merged"

    class Slow(Table):
        async def embed(self, texts, kind):
            if kind == "query":
                gate.set()                   # the merge ends, and the close after it, while the query is embedded
                await closing
            return await super().embed(texts, kind)

    s = MemoryStore(os.path.join(folder, "m.db"), Slow(TABLE), merger=merger)
    await s.remember("base")
    merging = asyncio.create_task(s.remember("similar"))
    await in_merger.wait()
    closing = asyncio.create_task(s.close())
    await asyncio.sleep(0.01)                # close() has been called and has not finished
    assert not closing.done()
    try:
        got = [h.text for h in await s.recall("base")]
    except Exception as e:
        got = f"{type(e).__name__}: {e}"
    await merging
    await s.close()
    return got

got = asyncio.run(go())
finish(folder, ["merged"], got, got != ["merged"])
