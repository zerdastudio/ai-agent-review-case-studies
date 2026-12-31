import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbedderChain, MemoryStore


class Switch:
    def __init__(self, model_id):
        self.model_id, self.down = model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise ConnectionError("down")
        return [[1.0, 0.0] if t == "base" else [0.8, 0.6] for t in texts]


async def recalled(folder, merged_text):
    main, backup = Switch("main@2"), Switch("backup@2")

    async def merger(old, new):
        main.down = True                      # the merged text is embedded by the backup: another space
        return merged_text

    async with MemoryStore(os.path.join(folder, merged_text + ".db"), EmbedderChain([main, backup]),
                           update_distance=0.1, merge_distance=0.5, merger=merger) as s:
        await s.remember("base")

        class During:
            async def rerank(self, query, documents):
                print("  during the rerank:", (await s.remember("similar")).op)
                return [1.0] * len(documents)

        hits = await s.recall("base", reranker=During())
        return [(h.text, h.model_id) for h in hits], (await s.get(1))["model_id"]


async def go(folder):
    control, _ = await recalled(folder, "other words")
    print(f"control, the merger changes the text: hits {control}")
    hits, stamp = await recalled(folder, "base")
    print("expected: no hit either, the merge moved the memory to", stamp)
    print(f"got:      {hits}")
    return control == [] and any(m != stamp for _, m in hits)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
