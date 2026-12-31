"""A recall at work when the store closes neither finishes nor raises StoreClosed: a bare CancelledError comes out."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


class Reranker:
    """Its own HTTP request is cancelled inside it (a client that shuts down); nobody cancels the caller."""
    def __init__(self):
        self.reached = asyncio.Event()

    async def rerank(self, query, documents):
        self.request = asyncio.ensure_future(asyncio.sleep(60))
        self.reached.set()
        await self.request


async def main(folder):
    s = MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder())
    await s.remember("deploys are frozen on fridays")
    r, got = Reranker(), None

    async def call():
        nonlocal got
        try:
            got = await s.recall("deploys", reranker=r)
        except BaseException as e:
            got = e
        return asyncio.current_task().cancelling()
    task = asyncio.create_task(call())
    await r.reached.wait()
    await s.close()
    r.request.cancel()
    requests = await task
    print("expected: StoreClosed, with the reranker's failure as its __cause__")
    print(f"got:      {got!r} (cancellations asked of the caller's task: {requests})")
    return requests == 0 and isinstance(got, asyncio.CancelledError) and not isinstance(got, StoreClosed)

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
