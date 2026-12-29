"""An embedder whose own inner task was cancelled: the chain does not go on to the backup, though nobody cancelled the call."""
import asyncio
import logging
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore  # noqa: E402

logging.disable(logging.CRITICAL)


class Primary:
    """Waits for a request made by a shared background task, which fails or is cancelled (a client shutting down)."""
    model_id = "primary@256"

    def __init__(self, how):
        self.how = how

    async def embed(self, texts, kind):
        request = asyncio.get_running_loop().create_future()
        if self.how == "fails":
            request.set_exception(ConnectionError("connection lost"))
        else:
            request.cancel()
        return await request


async def run(folder, how):
    async with MemoryStore(f"{folder}/{how}.db", EmbedderChain([Primary(how), HashingEmbedder()])) as s:
        try:
            d = await s.remember("Deploys are frozen on Fridays")
            got = f"{d.op} by {d.model_id}"
        except BaseException as e:
            got = f"raised {type(e).__name__}"
        return got, asyncio.current_task().cancelling(), (await s.stats())["active"]


async def main():
    folder = tempfile.mkdtemp()
    try:
        fails, cancelled = await run(folder, "fails"), await run(folder, "is cancelled")
    finally:
        shutil.rmtree(folder)
    print("expected: the primary failed and nobody cancelled remember, so the backup answers both times")
    for how, (got, requests, active) in (("fails", fails), ("is cancelled", cancelled)):
        print(f"got, the primary's request {how}: {got}; cancellations asked of the caller: {requests}; active {active}")
    return int(fails[0].startswith("add") and cancelled[1] == 0 and not cancelled[0].startswith("add"))


sys.exit(asyncio.run(main()))
