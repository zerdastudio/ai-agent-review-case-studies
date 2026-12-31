"""recall whose reranker's own request is cancelled while the store closes: CancelledError, not StoreClosed."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed

class Client:
    """A reranker whose HTTP request is a task of its own; closing the client cancels it, as real pools do."""
    def __init__(self):
        self.started, self.request = asyncio.Event(), None
    async def rerank(self, query, documents):
        self.request = asyncio.ensure_future(asyncio.sleep(3600))
        self.started.set()
        await self.request
        return [1.0] * len(documents)

async def go(folder):
    s = MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder())
    await s.remember("the client pays in 30 days")
    client = Client()
    call = asyncio.create_task(s.recall("client pays", reranker=client))
    await client.started.wait()
    await s.close()
    client.request.cancel()            # the request, never the recall
    try:
        await call
        return "an answer", call.cancelling()
    except BaseException as e:
        return type(e).__name__, call.cancelling()

folder = tempfile.mkdtemp()
try:
    got, asked = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("expected: StoreClosed (the store closed, and nobody cancelled the recall)")
print(f"got: {got}; cancellations asked of the recall: {asked}")
sys.exit(got not in ("StoreClosed", "an answer"))
