import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def go(folder):
    seen = []

    class Spy:
        async def rerank(self, query, documents):
            seen.append(len(documents))
            return [0.0] * len(documents)

    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for w in "apple river stone cloud tiger piano lemon rocket".split():
            await s.remember(f"{w} thing")
        for candidates in (1, 0):
            await s.recall("apple thing", k=2, reranker=Spy(), candidates=candidates)
    print("expected: with k=2, candidates=1 and candidates=0 are both raised to k: the reranker sees [2, 2]")
    print(f"got:      {seen}")
    return seen != [2, 2]


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
