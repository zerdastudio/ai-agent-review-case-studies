"""A memory reinforced while the reranker works comes back with the confidence it no longer has."""
import asyncio, logging, math, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(folder):
    e = Table({"o": at(0), "again": at(.01)})
    async with vm.MemoryStore(os.path.join(folder, "m.db"), e, reinforce=.3) as s:
        await s.remember("o")

        class Reranker:
            async def rerank(self, query, documents):
                print("during the rerank:", (await s.remember("again")).op)
                return [1.0] * len(documents)
        [hit] = await s.recall("o", reranker=Reranker())
        stored = (await s.get(hit.id))["confidence"]
    print(f"expected: confidence {stored} (in the file); got: {hit.confidence}")
    return hit.confidence != stored


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
