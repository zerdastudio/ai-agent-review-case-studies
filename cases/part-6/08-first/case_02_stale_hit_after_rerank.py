import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore


class During:
    def __init__(self, act):
        self.act = act

    async def rerank(self, query, documents):
        await self.act()
        return [1.0] * len(documents)


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        text = "The client pays invoices within 30 days"
        await s.remember(text)

        async def again():
            for _ in range(4):
                assert (await s.remember(text)).op == "update"
        [hit] = await s.recall(text, reranker=During(again))
        real = await s.get(1)
        print("expected confidence (in the file):", real["confidence"])
        print("got in the Hit:                   ", hit.confidence)
        [moved] = await s.recall(text, reranker=During(lambda: s.reembed(HashingEmbedder(64))))
        now = await s.get(1)
        print("after a reembed meanwhile, model_id in the file:", now["model_id"], "- in the Hit:", moved.model_id)
        return 1 if abs(hit.confidence - real["confidence"]) > 1e-9 else 0

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
sys.exit(code)
