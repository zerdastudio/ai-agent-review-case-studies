import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore

TEXT = "the client pays invoices within thirty days"


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(), reinforce=0.3) as s:
        await s.remember(TEXT, confidence=0.5)

        class Slow:                       # while the reranker works, the same fact is told again
            async def rerank(self, query, documents):
                print("meanwhile:", (await s.remember(TEXT)).op)
                return [1.0] * len(documents)

        [hit] = await s.recall("client pays invoices", reranker=Slow())
        real = (await s.get(hit.id))["confidence"]
        print("expected: hit.confidence ==", real, "(what the file held when the hit was re-read)")
        print("got:      hit.confidence ==", hit.confidence)
        return int(hit.confidence != real)


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
