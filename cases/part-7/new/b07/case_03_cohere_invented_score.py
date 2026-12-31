"""CohereReranker: a document the reply does not score gets an invented 0.0, and recall returns it as the score."""
import asyncio, os, shutil, sys, tempfile
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import CohereReranker, HashingEmbedder, MemoryStore


class Client:
    """Stands in for the Cohere SDK client: a reply that leaves out the document 0."""
    async def rerank(self, *, model, query, documents, top_n):
        return NS(results=[NS(index=i, relevance_score=0.9 - i / 10) for i in range(1, len(documents))])


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for t in ("alpha invoice", "alpha server", "alpha holiday"):
            await s.remember(t)
        print("the provider scored 2 of 3 documents; expected: ValueError (2 scores for 3 documents), "
              "or no score for the third")
        try:
            hits = await s.recall("alpha invoice", k=3, reranker=CohereReranker(client=Client()))
        except ValueError as e:
            print("got ValueError:", e)
            return False
        print("got:", [(h.text, h.distance, h.score) for h in hits])
        return any(h.score == 0.0 for h in hits)

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
