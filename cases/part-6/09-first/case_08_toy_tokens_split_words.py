"""The toy embedder and reranker cut a word in two at a joiner that is neither a space nor punctuation."""
import asyncio, logging, math, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import MemoryStore, calibrate
logging.disable(logging.CRITICAL)


def at(distance):
    """A unit vector at this cosine distance from [1, 0]."""
    c = 1.0 - distance
    return [c, math.sqrt(1.0 - c * c)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class During:
    """A reranker that keeps the order, while something else happens in the store."""
    def __init__(self, action=None):
        self.action, self.seen = action, 0

    async def rerank(self, query, documents):
        self.seen = len(documents)
        if self.action:
            await self.action()
        return [-float(i) for i in range(len(documents))]


import unicodedata
from vector_memory import HashingEmbedder, OverlapReranker


async def go(path):
    word = "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645"     # one Persian word ("I want"), with its usual U+200C
    two = word.replace("\u200c", " ")
    joiner = "\u200c"
    print("U+200C: category", unicodedata.category(joiner), "(punctuation is P*), isspace:", joiner.isspace())
    whole, split = await HashingEmbedder(256).embed([word, two], "document")
    [score] = await OverlapReranker().rerank(word, [two.split()[0]])
    print("expected: one word, so another vector than the two words apart, and no overlap (0.0) with its first part")
    print("got: same vector as two words:", whole == split, "- overlap with the first part:", score)
    return whole == split or score != 0.0


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
