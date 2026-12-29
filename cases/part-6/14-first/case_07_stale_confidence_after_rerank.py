import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

async def go(tmp):
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder(64), reinforce=0.3) as s:
        await s.remember("apple pie")
        class During:
            async def rerank(self, query, documents):
                print("while the reranker works:", (await s.remember("apple pie")).op)
                return [1.0] * len(documents)
        [hit] = await s.recall("apple", reranker=During())
        real = (await s.get(1))["confidence"]
    print("expected: confidence", real, "(what the file has)")
    print("got     : confidence", hit.confidence)
    return hit.confidence != real

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
