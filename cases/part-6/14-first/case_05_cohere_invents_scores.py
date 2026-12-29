import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

R = types.SimpleNamespace
class Client:      # a reply that scores one document of the ones it was sent
    async def rerank(self, model, query, documents, top_n):
        return R(results=[R(index=0, relevance_score=0.9)])

class Same:        # the same short answer, from a reranker of one's own
    async def rerank(self, query, documents): return [0.9]

async def go(tmp):
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder(256)) as s:
        await s.remember("apple pie"); await s.remember("banana bread")
        try: await s.recall("apple", reranker=Same())
        except ValueError as e: print("a reranker of one's own:", e)
        print("expected: ValueError too, the provider scored 1 document of 2")
        try: hits = await s.recall("apple", reranker=CohereReranker(client=Client()))
        except ValueError as e:
            print("got     : ValueError", e); return False
        print("got     :", [(h.text, h.score) for h in hits])
        return any(h.score == 0.0 for h in hits)

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
