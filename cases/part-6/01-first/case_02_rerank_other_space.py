"""A merge that moves a memory to another space during the rerank, and keeps its text: the hit must be left out."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbedderChain, MemoryStore


class Primary:
    model_id = "primary@2"
    calls_left = None               # None: always up
    async def embed(self, texts, kind):
        if self.calls_left is not None:
            if self.calls_left == 0:
                raise ConnectionError("primary down")
            self.calls_left -= 1
        return [[1.0, 0.7] if t == "new" else [1.0, 0.0] for t in texts]


class Backup:
    model_id = "backup@3"
    async def embed(self, texts, kind):
        return [[0.0, 0.0, 1.0] for _ in texts]


async def go(path, merged_text):
    async def merger(old, new):     # an LLM that answers `merged_text`
        return merged_text
    primary = Primary()
    async with MemoryStore(path, EmbedderChain([primary, Backup()]), update_distance=0.01, merge_distance=0.5,
                           merger=merger) as s:
        await s.remember("old")

        class During:
            async def rerank(self, query, documents):
                primary.calls_left = 1          # "new" gets the primary, the merged text gets the backup
                self.decision = await s.remember("new")
                primary.calls_left = None
                return [1.0] * len(documents)
        r = During()
        hits = await s.recall("old", k=1, reranker=r)
        return r.decision, hits, await s.get(1)

tmp = tempfile.mkdtemp()
try:
    res = {t: asyncio.run(go(os.path.join(tmp, f"{i}.db"), t)) for i, t in enumerate(("old and new", "old"))}
finally:
    shutil.rmtree(tmp)
for t, (d, hits, row) in res.items():
    print(f"merger returns {t!r}: {d.op}, memory now in {row['model_id']}")
    print("  expected: [] (left out: it moved to another space)")
    print("  got:     ", hits)
d, hits, row = res["old"]
assert d.op == "merge" and row["model_id"] == "backup@3" and res["old and new"][1] == []
sys.exit(1 if hits else 0)
