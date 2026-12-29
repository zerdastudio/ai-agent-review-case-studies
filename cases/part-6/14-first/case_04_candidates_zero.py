import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

class Count:
    seen = 0
    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [1.0] * len(documents)

async def go(tmp):
    got = {}
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder(256)) as s:
        for w in ("apple", "banana", "cherry", "lemon", "mango", "papaya", "quince", "grape"):
            await s.remember(w)
        for c in (1, 0):
            r = Count()
            await s.recall("apple", k=2, reranker=r, candidates=c)
            got[c] = r.seen
    print("k=2; expected: candidates=1 and candidates=0 are both raised to k, 2 documents to the reranker")
    print("got     : documents sent, by candidates:", got)
    return got[0] != 2

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
