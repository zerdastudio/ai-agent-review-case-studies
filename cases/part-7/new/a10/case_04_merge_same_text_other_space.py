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
    """The merger decides that the old text already says it all; the backup re-embeds it, as the primary is down."""
    vectors = {"old": [1.0, 0.0, 0.0], "new": [0.8, 0.6, 0.0]}
    primary = Table(vectors, "primary@3")
    backup = Table({"old": [0.0, 0.0, 1.0], "new": [0.0, 1.0, 0.0]}, "backup@3")

    async def merger(old, new):
        primary.up = False
        return old

    async with MemoryStore(path, EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("old")

        class Rerank:
            async def rerank(self, query, documents):
                d = await s.remember("new")
                print("during the rerank:", d)
                return [1.0] * len(documents)

        hits = await s.recall("old", reranker=Rerank())
        row = await s.get(1)
        print("in the file: model_id =", row["model_id"], " history:", [h["text"] for h in await s.history(1)])
    print("expected: [] (the merge moved #1 to another space)")
    print("got:", hits)
    return any(h.model_id != row["model_id"] for h in hits)

main(go)
