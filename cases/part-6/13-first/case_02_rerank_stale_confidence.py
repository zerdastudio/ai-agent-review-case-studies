"""A memory reinforced while the reranker works comes back with a confidence that is no longer in the file."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore


def main(folder):
    async def go():
        async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64), reinforce=0.4) as s:
            await s.remember("client pays invoices monthly", confidence=0.5)

            class Slow:
                async def rerank(self, query, documents):
                    self.op = (await s.remember("client pays invoices monthly")).op
                    return [1.0] * len(documents)
            r = Slow()
            [hit] = await s.recall("client pays invoices", reranker=r)
            return r.op, hit, await s.get(1)
    op, hit, row = asyncio.run(go())
    print(f"during the rerank: {op}")
    print(f"expected confidence (the file, re-read by recall after the rerank): {row['confidence']}")
    print(f"got in the hit: {hit.confidence}")
    return op == "update" and abs(hit.confidence - row["confidence"]) > 1e-9


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
