import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    """An embedder of our own: a table of vectors."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(main):
    tmp = tempfile.mkdtemp()
    try:
        bad = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


def main(tmp):
    texts = [f"m{i}" for i in range(40)]
    seen = []

    class Count:
        async def rerank(self, query, documents):
            seen.append(len(documents))
            return [float(i) for i in range(len(documents))]    # prefers the farthest it is shown

    async def go():
        table = {t: at(0.04 * i) for i, t in enumerate(texts)}
        async with vm.MemoryStore(os.path.join(tmp, "a.db"), Table(table), update_distance=0,
                                  merge_distance=0.0001) as s:
            for t in texts:
                await s.remember(t)
            for c in (1, 0):
                hits = await s.recall("m0", k=2, reranker=Count(), candidates=c)
                print(f"k=2, candidates={c}: expected 2 documents reranked, got {seen[-1]}; hits",
                      [h.text for h in hits])
    asyncio.run(go())
    return seen[0] == 2 and seen[1] != 2


finish(main)
