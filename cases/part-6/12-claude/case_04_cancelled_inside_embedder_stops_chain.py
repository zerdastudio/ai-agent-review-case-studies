"""The main embedder fails with a CancelledError of its own (nobody cancelled the call): the fallback is not asked."""
import asyncio, logging, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


class Batching:
    """Waits for a shared background request, which has died: awaiting it raises CancelledError."""
    model_id = "main@2"

    async def embed(self, texts, kind):
        request = asyncio.get_running_loop().create_future()
        request.cancel()
        return await request


def main(folder):
    async def go():
        async with vm.MemoryStore(os.path.join(folder, "m.db"), vm.EmbedderChain([Batching(), vm.HashingEmbedder()])) as s:
            try:
                got = (await s.remember("the client pays")).model_id
            except BaseException as e:
                got = type(e).__name__
            return got, asyncio.current_task().cancelling(), (await s.stats())["active"]
    got, requests, active = asyncio.run(go())
    print("expected: the backup answers (hashing-bow@256), or EmbeddingError")
    print(f"got: {got}; cancellations asked by the caller: {requests}; memories stored: {active}")
    return got == "CancelledError" and requests == 0


folder = tempfile.mkdtemp()
try:
    bad = main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
