"""A merge that moves a memory to another space during the rerank, and leaves its text as it was: recall must leave it out."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, MemoryStore

VEC = {"base": [1.0, 0.0, 0.0], "similar": [0.8, 0.6, 0.0]}


class Emb:
    def __init__(self, model_id, sign):
        self.model_id, self.sign, self.up = model_id, sign, True

    async def embed(self, texts, kind):
        if not self.up:
            raise ConnectionError("down")
        return [[self.sign * x for x in VEC[t]] for t in texts]


def main(folder):
    async def go(merged_text):
        VEC["base, reworded"] = VEC["base"]
        primary, backup = Emb("primary@3", 1.0), Emb("backup@3", -1.0)

        async def merger(old, new):       # the primary goes down while the LLM works
            primary.up = False
            return merged_text

        path = os.path.join(folder, merged_text.replace(" ", "_") + ".db")
        async with MemoryStore(path, EmbedderChain([primary, backup]),
                               update_distance=0.05, merge_distance=0.5, merger=merger) as s:
            await s.remember("base")

            class Slow:
                async def rerank(self, query, documents):
                    self.decision = await s.remember("similar")
                    return [1.0] * len(documents)
            r = Slow()
            hits = await s.recall("base", reranker=r)
            return r.decision, hits, await s.get(1)

    d, hits, row = asyncio.run(go("base, reworded"))
    print("control, the merge changes the text:", d.op, "-> file:", row["model_id"], "hits:", hits)
    control = hits == []
    d, hits, row = asyncio.run(go("base"))
    print("the merge keeps the text:           ", d.op, "-> file:", row["model_id"], "hits:", hits)
    print("expected: no hits in both, the merge moved the memory to backup@3")
    return control and d.op == "merge" and row["model_id"] == "backup@3" and len(hits) > 0


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
