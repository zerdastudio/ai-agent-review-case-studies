"""A reranker that answers {document index: score} has its KEYS used as the scores: the order is wrong, without an error."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


class ByIndex:
    async def rerank(self, query, documents):
        return {i: (0.9 if "apple" in d else 0.1) for i, d in enumerate(documents)}


async def main():
    async with MemoryStore(os.path.join(TMP, "m.db"), HashingEmbedder()) as s:
        await s.remember("apple pie")
        await s.remember("banana split")
        try:
            return await s.recall("apple", k=1, reranker=ByIndex())
        except (ValueError, TypeError) as e:
            return e

try:
    got = asyncio.run(main())
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("expected: 'apple pie' with score 0.9, or an error: the reply is not a list of scores")
print("got     :", got)
bad = isinstance(got, list) and (got[0].text != "apple pie" or got[0].score != 0.9)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
