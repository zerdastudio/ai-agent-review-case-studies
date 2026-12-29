"""recall(candidates=0) is not raised to k: it silently becomes 3k."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


class Last:
    """Prefers the last document it is shown, and remembers how many it saw."""
    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [float(i) for i in range(len(documents))]


async def main(folder):
    table = {f"m{i}": at(0.2 * i) for i in range(6)}
    got = {}
    async with MemoryStore(os.path.join(folder, "m.db"), Table(table), update_distance=0.0001,
                           merge_distance=0.0002) as s:
        for t in table:
            await s.remember(t)
        for c in (1, 0):
            r = Last()
            hits = await s.recall("m0", k=1, reranker=r, candidates=c)
            got[c] = (r.seen, [h.text for h in hits])
    print("candidates=1, k=1: (documents seen, answer) =", got[1])
    print("candidates=0, k=1: expected the same, raised to k: (1, ['m0'])")
    print("candidates=0, k=1: got", got[0])
    return got[0] != (1, ["m0"])


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
