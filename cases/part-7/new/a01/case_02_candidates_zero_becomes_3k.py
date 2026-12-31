"""candidates=0 is not raised to k: it silently becomes the default 3k."""
import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder that answers from a table of vectors."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go(path):
    seen = []

    class Likes:
        async def rerank(self, query, documents):
            seen.append(len(documents))
            return [float(i) for i in range(len(documents))]     # prefers the farthest candidate
    table = {"near": [1.0, 0.0], "mid": [0.0, 1.0], "far": [-1.0, 0.0], "q": [1.0, 0.1]}
    async with MemoryStore(path, Table(table)) as s:
        for t in ("near", "mid", "far"):
            await s.remember(t)
        got = {c: (await s.recall("q", k=1, reranker=Likes(), candidates=c))[0].text for c in (-1, 0, 1)}
    print("expected: candidates -1, 0 and 1 are all raised to k=1: 1 document reranked, answer 'near'")
    print(f"got:      documents reranked {seen}, answers {got}")
    return seen[1] != 1 or got[0] != "near"


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
