import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Table:
    """A small embedder: a fixed vector for each text; `up = False` makes it fail."""
    def __init__(self, table, model_id):
        self.table, self.model_id, self.up = table, model_id, True

    async def embed(self, texts, kind):
        if not self.up:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def main(go):
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go(path):
    seen = []

    class Rerank:
        async def rerank(self, query, documents):
            seen.append(len(documents))
            return [-float(i) for i in range(len(documents))]

    async with MemoryStore(path, HashingEmbedder()) as s:
        for t in ("alpha bravo", "charlie delta", "echo foxtrot", "golf hotel", "india juliet", "kilo lima"):
            assert (await s.remember(t)).op == "add"
        await s.recall("alpha bravo", k=2, reranker=Rerank(), candidates=1)
        await s.recall("alpha bravo", k=2, reranker=Rerank(), candidates=0)
    print("expected: with k=2, candidates=1 and candidates=0 both send k=2 documents to the reranker")
    print("got: candidates=1 ->", seen[0], " candidates=0 ->", seen[1])
    return seen != [2, 2]

main(go)
