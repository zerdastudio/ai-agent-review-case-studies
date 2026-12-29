import asyncio, logging, os, shutil, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)

class Primary:                       # one stamp; its endpoint serves queries at another size
    model_id = "m@native"
    def __init__(self): self.asked, self.go_on, self.hold = asyncio.Event(), asyncio.Event(), True
    async def embed(self, texts, kind):
        if kind == "document": return [[1.0, 0.0] for _ in texts]
        if self.hold:
            self.asked.set(); await self.go_on.wait()
        return [[1.0, 0.0, 0.0] for _ in texts]
class Backup:                        # same model, same stamp, right size
    model_id = "m@native"
    async def embed(self, texts, kind): return [[1.0, 0.0] for _ in texts]

async def go(tmp):
    p = Primary()
    async with MemoryStore(os.path.join(tmp, "m.db"), EmbedderChain([p, Backup()])) as s:
        crossing = asyncio.create_task(s.recall("q"))       # begins while the stamp has no size yet
        await p.asked.wait()
        await s.remember("the client pays in 30 days")      # now the stamp has size 2 in the file
        p.go_on.set()
        got = [h.text for h in await crossing]
        p.hold = False
        same = [h.text for h in await s.recall("q")]        # same query, same answers from the embedders
    print("expected: the 3-number query is refused (the stamp has 2 here), the backup answers:", same)
    print("got     :", got)
    return same == ["the client pays in 30 days"] and got == []

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
