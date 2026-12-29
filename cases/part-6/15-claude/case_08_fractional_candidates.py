import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    model_id = "t@2"
    async def embed(self, texts, kind):
        c = [1 - 0.04 * int(t[1:]) for t in texts]
        return [[x, (1 - x * x) ** 0.5] for x in c]


async def go(tmp):
    seen = []

    class PrefersLast:
        async def rerank(self, query, documents):
            seen.append(len(documents))
            return [float(i) for i in range(len(documents))]
    async with vm.MemoryStore(os.path.join(tmp, "a.db"), Table(), update_distance=0, merge_distance=0.0001) as s:
        for i in range(40):
            await s.remember(f"m{i}")
        for c in (7, 2.5 * 3, 8):
            hits = await s.recall("m0", k=3, reranker=PrefersLast(), candidates=c)
            print(f"k=3, candidates={c}: {seen[-1]} documents reranked, best hit {hits[0].text}")
        plain = await s.recall("m0", k=1.5)
        print("k=1.5 without a reranker: at most 2 hits expected, got", len(plain))
    print("expected for 7.5: 7 or 8 documents, never the whole store")
    return seen[1] > 8 or len(plain) > 2


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(bad)
