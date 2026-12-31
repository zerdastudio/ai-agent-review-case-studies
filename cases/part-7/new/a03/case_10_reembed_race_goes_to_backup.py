"""A fact told while a reembed changes its stamp's size must be compared with the memories the reembed moved."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *

class Sized:
    def __init__(self, model_id, size): self.model_id, self.size, self.gate, self.asked = model_id, size, None, None
    async def embed(self, texts, kind):
        if self.gate is not None:
            self.asked.set()
            await self.gate.wait()
        return [[1.0] * self.size for _ in texts]

async def go(path):
    # a backup endpoint wrote first under the primary's stamp, with 3 numbers; the primary gives 4 (README, step 1)
    async with MemoryStore(path, Sized("small@native", 3)) as s:
        await s.remember("the client pays monthly")
    primary, other = Sized("small@native", 4), Sized("other@native", 5)
    async with MemoryStore(path, EmbedderChain([primary, other])) as s:
        mover = Sized("small@native", 4)
        mover.gate, mover.asked = asyncio.Event(), asyncio.Event()
        moving = asyncio.create_task(s.reembed(mover))
        await mover.asked.wait()
        told = asyncio.create_task(s.remember("the client pays monthly"))   # waits for the reembed
        await asyncio.sleep(0.5)
        waited = not told.done()
        mover.gate.set()
        print("reembed changed", await moving)
        d = await told
        print("remember waited for the reembed:", waited)
        print("expected: update of #1, which has the primary's 4 numbers when the decision is made")
        print("got:     ", d)
        print("spaces:  ", (await s.stats())["by_model"])
        again = await s.remember("the client pays monthly")
        print("the same call after it:", again.op, "#%d" % again.memory_id, again.model_id)
        return waited and d.op == ADD and d.model_id == "other@native" and again.op == UPDATE and again.memory_id == 1

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
