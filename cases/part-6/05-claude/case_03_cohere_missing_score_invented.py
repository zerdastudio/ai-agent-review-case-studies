import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from types import SimpleNamespace as NS
from vector_memory import CohereReranker, HashingEmbedder, MemoryStore


class ShortReply:
    """A stand-in client whose reply leaves one document out; the others get the scores it gave."""
    async def rerank(self, *, model, query, documents, top_n):
        return NS(results=[NS(index=i, relevance_score=-1.0 - i) for i in range(len(documents) - 1)])


class SameButPlain:
    """The same short reply from a reranker that returns it as it is."""
    async def rerank(self, query, documents):
        return [-1.0 - i for i in range(len(documents) - 1)]


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(256)) as s:
        for t in ("invoices paid monthly", "deploys frozen friday", "staging reset monday"):
            await s.remember(t)
        try:
            await s.recall("invoices paid", k=1, reranker=SameButPlain())
        except ValueError as e:
            print("two scores for three documents, own reranker: ValueError:", e)
        print("expected with CohereReranker: an error too, or no score that the reranker did not give")
        try:
            hits = await s.recall("invoices paid", k=1, reranker=CohereReranker(client=ShortReply()))
        except Exception as e:
            print("got:", repr(e))
            return False
    print("got:", hits, "(scores in the reply: -1.0, -2.0)")
    return hits[0].score not in (-1.0, -2.0)

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
