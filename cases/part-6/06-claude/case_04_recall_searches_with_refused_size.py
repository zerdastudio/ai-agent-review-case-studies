"""recall does not check the size again after the wait: a query of the refused size finds nothing."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import *


class Main:
    """Down for documents; its query answer takes a moment."""
    model_id = "m"
    def __init__(self): self.asked, self.go = asyncio.Event(), asyncio.Event()
    async def embed(self, texts, kind):
        if kind == DOCUMENT: raise ConnectionError("down")
        self.asked.set()
        await self.go.wait()
        return [[1., 0., 0., 0.] for _ in texts]


class Backup:
    """Another endpoint under the same name, with another size."""
    model_id = "m"
    async def embed(self, texts, kind): return [[1., 0.] for _ in texts]


async def go(d):
    main = Main()
    async with MemoryStore(os.path.join(d, "m.db"), EmbedderChain([main, Backup()])) as s:
        asking = asyncio.create_task(s.recall("invoices"))
        await main.asked.wait()
        x = await s.remember("The client pays invoices")     # gives the stamp its size, 2, before the query's answer
        main.go.set()
        during = [h.text for h in await asking]
        after = [h.text for h in await s.recall("invoices")]
        print("stored before the query was answered:", x.op, x.model_id, "| the same recall, asked again:", after)
        print("expected: the answer of 4 numbers is refused, the backup answers:", after)
        print("got:     ", during)
        return 1 if after and not during else 0
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
