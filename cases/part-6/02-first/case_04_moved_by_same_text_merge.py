"""A merge that moves a memory to another space during the rerank is not left out if its text stays the same."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


class During:
    def __init__(self, action):
        self.action = action

    async def rerank(self, query, documents):
        await self.action()
        return [1.0] * len(documents)


async def one(path, merged_text):
    table = {"base": at(0), "similar": at(0.2), "merged": at(0.05)}
    primary, backup = Table(dict(table)), Table(dict(table), "backup@2")

    async def merger(old, new):       # the primary goes down while the merger works
        primary.table.clear()
        return merged_text
    async with MemoryStore(path, EmbedderChain([primary, backup]), update_distance=0.1, merge_distance=0.5,
                           merger=merger) as s:
        await s.remember("base")
        ops = []

        async def write():
            ops.append((await s.remember("similar")).op)
        hits = await s.recall("base", reranker=During(write))
        return ops, [(h.text, h.model_id) for h in hits], (await s.get(1))["model_id"]


async def main(folder):
    print("merger returns a new text: (ops, hits, stamp in the file) =", await one(os.path.join(folder, "a"), "merged"))
    ops, hits, stamp = await one(os.path.join(folder, "b"), "base")
    print("merger keeps the old text: expected hits [] too, since the merge moved the memory to backup@2")
    print("merger keeps the old text: got", (ops, hits, stamp))
    return ops == ["merge"] and stamp == "backup@2" and hits != []


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
