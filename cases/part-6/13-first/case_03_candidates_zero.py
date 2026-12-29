"""candidates=0 must be raised to k; it silently becomes the default 3k."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore


def main(folder):
    async def go():
        async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(256)) as s:
            for t in ("apple", "apple banana", "apple cherry grape", "zebra", "violin", "tractor"):
                await s.remember(t)
            seen = {}
            for c in (-1, 0, 1):
                class Last:
                    async def rerank(self, query, documents):
                        seen[c] = len(documents)
                        return [float(i) for i in range(len(documents))]
                [hit] = await s.recall("apple", k=1, candidates=c, reranker=Last())
                print(f"k=1, candidates={c}: the reranker saw {seen[c]}, recall returned {hit.text!r}")
            return seen
    seen = asyncio.run(go())
    print("expected: 1 document each time (never fewer than k, and no more than asked)")
    return seen[1] == 1 and seen[0] != 1


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
