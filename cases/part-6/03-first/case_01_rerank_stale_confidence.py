import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


class Slow:
    def __init__(self, store): self.store = store
    async def rerank(self, query, documents):
        for _ in range(4):                       # meanwhile the agent is told the same fact again
            assert (await self.store.remember("fact")).op == "update"
        return [1.0] * len(documents)


async def go():
    async with MemoryStore(os.path.join(TMP, "m.db"), Table({"fact": [1.0, 0.0]})) as s:
        await s.remember("fact")
        [hit] = await s.recall("fact", reranker=Slow(s))
        return hit.confidence, (await s.get(1))["confidence"]

got, stored = asyncio.run(go())
print(f"expected: hit.confidence == {stored} (what the file holds when recall reads the memory again)")
print(f"got:      hit.confidence == {got}")
finish(abs(got - stored) > 1e-9)
