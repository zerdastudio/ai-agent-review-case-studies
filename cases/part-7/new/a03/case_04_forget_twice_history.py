"""Forgetting a forgotten memory must not add to its history a text it did not have again."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *

async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("client pays invoices monthly")
        await s.forget(1, "user asked")
        before = await s.history(1)
        await s.forget(1, "retry")
        after = await s.history(1)
    print("the memory had 1 text and was forgotten once; expected history:", [(h["text"], h["reason"]) for h in before])
    print("got after a second forget:", [(h["text"], h["reason"]) for h in after])
    return len(after) != 1

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
