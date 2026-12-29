"""recall with a reranker returns the old confidence of a memory reinforced while the reranker worked."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore

async def main(tmp):
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder(), reinforce=0.3) as m:
        text = "The client pays invoices within 30 days."
        d = await m.remember(text, confidence=0.5)
        class R:
            async def rerank(self, query, docs):
                u = await m.remember(text)
                print("while the reranker works:", u.op, "of memory", u.memory_id)
                return [1.0] * len(docs)
        hit = (await m.recall("client invoices", k=1, reranker=R()))[0]
        row = await m.get(d.memory_id)
        print("expected: the confidence in the file,", row["confidence"])
        print("got     :", hit.confidence)
        return abs(hit.confidence - row["confidence"]) > 1e-9
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
