import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import *


async def main(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        d = await s.remember("alpha beta gamma")
        await s.forget(d.memory_id, "wrong")
        await s.forget(d.memory_id, "wrong")       # a retry: the memory is forgotten already
        got = [(h["text"], h["reason"]) for h in await s.history(d.memory_id)]
    print("expected: the memory had one text, so one entry")
    print("got:     ", got)
    return len(got) != 1


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(asyncio.wait_for(main(os.path.join(folder, "m.db")), 20))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
