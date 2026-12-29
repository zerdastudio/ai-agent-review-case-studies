import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go():
    # the backup is another model: for it "old" points elsewhere
    main = Table({"old": [1.0, 0.0], "new": [0.8, 0.6], "query": [1.0, 0.0]})
    backup = Table({"old": [0.0, 1.0]}, "backup@2")

    async def merger(old, new):       # the old text already says what the new one says; then the main model fails
        main.down = True
        return old

    async with MemoryStore(os.path.join(TMP, "m.db"), EmbedderChain([main, backup]), merger=merger) as s:
        await s.remember("old")

        class Slow:
            async def rerank(self, query, documents):
                d = await s.remember("new")
                print("meanwhile:", d.op, "->", d.model_id)
                return [1.0] * len(documents)
        hits = await s.recall("query", reranker=Slow())
        return hits, await s.get(1)

hits, row = asyncio.run(go())
print("in the file:", row)
print("expected: [] (the merge moved the memory to another space: left out)")
print("got:     ", hits)
finish(row["model_id"] == "backup@2" and any(h.model_id != row["model_id"] for h in hits))
