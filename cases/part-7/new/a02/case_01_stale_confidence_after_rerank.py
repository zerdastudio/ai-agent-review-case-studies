import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import HashingEmbedder, MemoryStore


class Slow:
    """A reranker during which the same fact is told again (another task of the agent)."""
    def __init__(self, store):
        self.store = store

    async def rerank(self, query, documents):
        self.decision = await self.store.remember("The client pays within thirty days")
        return [1.0] * len(documents)


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64), reinforce=0.2) as s:
        await s.remember("The client pays within thirty days")
        slow = Slow(s)
        [hit] = await s.recall("client pays", reranker=slow)
        assert slow.decision.op == "update"
        return hit.confidence, (await s.get(1))["confidence"]


folder = tempfile.mkdtemp()
try:
    got, in_file = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print(f"expected: Hit.confidence == {in_file} (what the file has when recall reads it again)")
print(f"got:      Hit.confidence == {got}")
sys.exit(1 if got != in_file else 0)
