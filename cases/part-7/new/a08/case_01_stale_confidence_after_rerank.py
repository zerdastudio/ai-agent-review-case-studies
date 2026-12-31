import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import MemoryStore

class Table:
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), Table({"base": [1.0, 0.0]})) as s:
        await s.remember("base", confidence=0.5)

        class Slow:
            async def rerank(self, query, documents):
                await s.remember("base")          # the same fact told again: reinforced
                return [1.0] * len(documents)

        [hit] = await s.recall("base", reranker=Slow())
        now = (await s.get(hit.id))["confidence"]
    print(f"expected: hit.confidence == {now} (what the file holds)")
    print(f"got:      hit.confidence == {hit.confidence}")
    return hit.confidence != now


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
