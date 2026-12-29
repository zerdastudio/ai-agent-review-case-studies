"""A memory forgotten during the rerank is not replaced: recall(k=1) returns nothing while the store has another memory."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import vector_memory as vm
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Forgets:
    def __init__(self, store):
        self.store = store

    async def rerank(self, query, documents):
        await self.store.forget(1)
        return [1.0] * len(documents)


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64)) as s:
        await s.remember("client pays invoices")
        await s.remember("client pays late")
        got = await s.recall("client pays invoices", k=1, candidates=1, reranker=Forgets(s))
        after = await s.recall("client pays invoices", k=1)
        print("active:", (await s.stats())["active"])
    print("expected 1 hit, the best the store has:", [h.text for h in after])
    print("got", got)
    return not got and bool(after)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
