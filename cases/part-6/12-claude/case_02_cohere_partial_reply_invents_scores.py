"""CohereReranker fills the documents missing from the reply with 0.0, so the store's check on the number of scores never sees it."""
import asyncio, logging, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


class Client:
    """Scores only the first document it is given."""
    async def rerank(self, *, model, query, documents, top_n):
        return types.SimpleNamespace(results=[types.SimpleNamespace(index=0, relevance_score=0.4)])


class Short:
    """The same partial answer, from a reranker that passes it on as it is."""
    async def rerank(self, query, documents):
        return [0.4]


def main(folder):
    async def go():
        async with vm.MemoryStore(os.path.join(folder, "m.db"), vm.HashingEmbedder()) as s:
            for t in ("red apple", "red lorry", "red bicycle"):
                await s.remember(t)
            try:
                await s.recall("red apple", reranker=Short())
                plain = "accepted"
            except ValueError as e:
                plain = f"ValueError: {e}"
            try:
                hits = await s.recall("red apple", reranker=vm.CohereReranker(client=Client()))
                return plain, [(h.text, h.score) for h in hits]
            except Exception as e:
                return plain, e
    plain, got = asyncio.run(go())
    print("one score for three documents, any reranker:", plain)
    print("expected with CohereReranker: an error too, or no score for what was not scored")
    print("got:", got)
    return isinstance(got, list) and sum(s == 0.0 for _, s in got) == 2


folder = tempfile.mkdtemp()
try:
    bad = main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
