import asyncio, logging, os, shutil, sqlite3, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vector_memory
from vector_memory import *
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


# During the rerank the memory is merged into the backup's space, and the merger answers with the old text unchanged.
class Table:
    def __init__(self, model_id):
        self.model_id, self.down = model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise ConnectionError("down")
        return [{"base": [1.0, 0.0], "similar": [0.8, 0.6]}[t] for t in texts]


async def main(merged_text):
    primary, backup = Table("primary@2"), Table("backup@2")

    async def merger(old, new):
        primary.down = True            # the primary fails now: the merged text is embedded by the backup
        return merged_text

    class Rerank:
        async def rerank(self, query, documents):
            await s.remember("similar")
            return [1.0] * len(documents)

    async with MemoryStore(os.path.join(TMP, "m.db"), EmbedderChain([primary, backup]), update_distance=0.1,
                           merge_distance=0.5, merger=merger) as s:
        await s.remember("base")
        hits = await s.recall("base", reranker=Rerank())
        return hits, await s.get(1), await s.history(1)

hits, row, history = asyncio.run(main("base"))
print("in the file:", row, "history:", len(history))
print("expected: [] (the merge moved the memory to another space)")
print("got     :", hits)
finish(row["model_id"] == "backup@2" and len(history) == 1 and bool(hits))
