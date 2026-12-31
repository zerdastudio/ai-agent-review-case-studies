import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import EmbedderChain, MemoryStore

V = {"base": [1.0, 0.0], "similar": [0.8, 0.6]}
class Fixed:
    def __init__(self, name, vectors):
        self.model_id, self.vectors, self.up = name, vectors, True
    async def embed(self, texts, kind):
        if not self.up:
            raise ConnectionError("down")
        return [self.vectors[t] for t in texts]

primary = Fixed("primary@2", V)
backup = Fixed("backup@2", {"base": [0.0, 1.0], "similar": [0.0, 1.0]})

def merger_returning(text):
    async def merger(old, new):
        primary.up = False                 # the provider goes down while the merger works
        return text
    return merger

async def go(path, text):
    primary.up = True
    async with MemoryStore(path, EmbedderChain([primary, backup]), update_distance=0.1, merge_distance=0.3,
                           merger=merger_returning(text)) as s:
        await s.remember("base")
        class During:
            async def rerank(self, query, documents):
                self.did = await s.remember("similar")
                return [1.0] * len(documents)
        during = During()
        hits = await s.recall("base", reranker=during)
        assert during.did.op == "merge"
        return hits, await s.get(1)

folder = tempfile.mkdtemp()
try:
    changed, _ = asyncio.run(go(os.path.join(folder, "a.db"), "similar"))
    same, row = asyncio.run(go(os.path.join(folder, "b.db"), "base"))
finally:
    shutil.rmtree(folder)
print(f"merge with a new text, moved to backup@2:      {changed}")
print(f"merge that keeps the text, now in the file as: {row['model_id']}")
print("expected: [] (the merge moved the memory to another space: left out)")
print(f"got:      {same}")
sys.exit(1 if same and row["model_id"] == "backup@2" else 0)
