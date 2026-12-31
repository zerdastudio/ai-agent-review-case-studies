"""A primary embedder whose shared login is cancelled by one caller's timeout: the other caller, which nobody
cancelled, must get the backup's answer (or an EmbeddingError), not a CancelledError and a lost text."""
import asyncio
import logging
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore  # noqa: E402

logging.disable(logging.CRITICAL)


class SharedLogin:
    """Every request waits for the same login task, as a client that logs in once does."""
    model_id = "primary@64"

    def __init__(self):
        self.login = None
        self.inner = HashingEmbedder(64)

    async def embed(self, texts, kind):
        if self.login is None:
            self.login = asyncio.create_task(asyncio.sleep(3))
        await self.login
        return await self.inner.embed(texts, kind)


async def main(folder):
    chain = EmbedderChain([SharedLogin(), HashingEmbedder(64, name="backup")])
    async with MemoryStore(os.path.join(folder, "m.db"), chain) as memory:
        async def impatient():
            try:
                await asyncio.wait_for(memory.recall("invoices"), 0.3)
            except TimeoutError:
                pass

        group_error = None
        try:
            async with asyncio.TaskGroup() as group:
                group.create_task(impatient())
                await asyncio.sleep(0.1)
                told = group.create_task(memory.remember("the client pays in 30 days"))
        except BaseException as e:
            group_error = e
        requests = told.cancelling()          # how many times somebody asked to cancel this call
        outcome = "CancelledError" if told.cancelled() else repr(told.exception() or told.result().model_id)
        return requests, outcome, group_error, (await memory.stats())["active"]


folder = tempfile.mkdtemp()
try:
    requests, outcome, group_error, active = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("expected: nobody cancelled `remember`, so the backup answers ('backup@64') and 1 memory is stored")
print(f"got: cancel requests on it: {requests}; outcome: {outcome}; error seen by the TaskGroup: {group_error}; "
      f"memories stored: {active}")
bad = requests == 0 and outcome == "CancelledError" and active == 0
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
