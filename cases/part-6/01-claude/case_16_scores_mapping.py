"""A reranker that answers {document index: score}: the keys are taken for the scores, and the worst memory wins."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


class ByIndex:
    async def rerank(self, query, documents):
        self.given = {i: (0.9 if "invoices" in d else 0.1) for i, d in enumerate(documents)}
        self.documents = documents
        return self.given


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("The client pays invoices within 30 days.")
        await s.remember("The coffee machine is on the second floor.")
        r = ByIndex()
        try:
            [hit] = await s.recall("client invoices", k=1, reranker=r)
        except (ValueError, TypeError) as e:
            return r, e
        return r, hit

tmp = tempfile.mkdtemp()
try:
    r, hit = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print(f"the reranker's scores: {[(d, r.given[i]) for i, d in enumerate(r.documents)]}")
print("expected: the invoices memory with score 0.9, or an error; got:", hit)
sys.exit(0 if isinstance(hit, Exception) or hit.score == 0.9 else 1)
