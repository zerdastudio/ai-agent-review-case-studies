"""recall(candidates=0) hands the reranker 3k candidates instead of k."""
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
    e = Table({str(i): at(i / 10) for i in range(9)})
    seen = {}
    async with vm.MemoryStore(os.path.join(folder, "m.db"), e, update_distance=.001, merge_distance=.002) as s:
        for i in range(9):
            await s.remember(str(i))
        for c in (0, 1, 2):
            class Reranker:
                async def rerank(self, query, documents):
                    seen[c] = len(documents)
                    return [float(d) for d in documents]        # prefers the farthest
            hits = await s.recall("0", k=2, reranker=Reranker(), candidates=c)
            print(f"candidates={c}, k=2: the reranker saw {seen[c]}, hits {[h.text for h in hits]}")
    print("expected: 0 is raised to k=2, like 1; got:", seen[0])
    return seen[1] == 2 and seen[0] != 2


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
