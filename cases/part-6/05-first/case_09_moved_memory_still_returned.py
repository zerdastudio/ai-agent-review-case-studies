import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import EmbedderChain, MemoryStore


class Fixed:
    def __init__(self, model_id):
        self.model_id, self.table = model_id, {"base": [1.0, 0.0], "similar": [0.8, 0.6]}

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class During:
    def __init__(self, action):
        self.action = action

    async def rerank(self, query, documents):
        await self.action()
        return [1.0] * len(documents)


async def main(folder):
    primary, backup = Fixed("primary@2"), Fixed("backup@2")

    async def merger(old, new):        # the old text already says it all; meanwhile the primary goes down
        primary.table = {}
        return old

    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("base")
        decisions = []

        async def merge():
            decisions.append(await s.remember("similar"))
        hits = await s.recall("base", reranker=During(merge))
        now = await s.get(1)
        print(f"during the rerank: {decisions[0].op} of #1, which is now in the space {now['model_id']}")
        print("expected: [] (the merge moved it to another space)")
        print("got:     ", hits)
        return decisions[0].op == "merge" and now["model_id"] == "backup@2" and len(hits) > 0

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
