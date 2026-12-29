import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

async def go(tmp):
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder(64)) as s:
        await s.remember("the only text this memory ever had")
        await s.forget(1, "user asked")
        await s.forget(1, "cleanup job")
        h = [(x["text"], x["reason"]) for x in await s.history(1)]
    print("expected: one text in the history, the memory had one")
    print("got     :", h)
    return len(h) != 1

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
