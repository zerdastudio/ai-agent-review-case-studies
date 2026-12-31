"""A call at work when the store closes "finishes or raises StoreClosed". With a reranker whose own request is
cancelled, recall raises CancelledError, though nobody cancelled the caller."""
import asyncio, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from vector_memory import HashingEmbedder, MemoryStore, StoreClosed


class Reranker:
    def __init__(self):
        self.asked, self.request = asyncio.Event(), None

    async def rerank(self, query, documents):
        self.request = asyncio.ensure_future(asyncio.sleep(60))   # its own HTTP request
        self.asked.set()
        await self.request
        return [1.0] * len(documents)


async def main(folder):
    store = MemoryStore(f"{folder}/m.db", HashingEmbedder())
    await store.remember("zebra violin")
    r = Reranker()
    call = asyncio.create_task(store.recall("zebra", reranker=r))
    await r.asked.wait()
    await store.close()
    r.request.cancel()          # the client drops its request; the caller's task is not cancelled
    await asyncio.wait([call])
    asked_to_stop = call.cancelling()
    got = "CancelledError" if call.cancelled() else type(call.exception()).__name__
    print("cancellations requested on the caller's task:", asked_to_stop)
    print("expected: StoreClosed (the store closed while the reranker worked)")
    print("got:     ", got)
    return got != StoreClosed.__name__ and asked_to_stop == 0

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
