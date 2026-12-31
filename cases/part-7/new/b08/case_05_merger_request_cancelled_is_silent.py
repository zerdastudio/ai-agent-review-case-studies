"""A request cancelled inside the merger's own client passes for a cancellation by the caller: the memory is lost, and
a TaskGroup around `remember` reports nothing."""
import asyncio
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import MemoryStore  # noqa: E402

OLD, NEW = "The client pays in 30 days.", "The client pays in 30 days, by bank transfer."


class Two:
    model_id = "two@2"

    async def embed(self, texts, kind):
        return [[1.0, 0.0] if t == OLD else [0.8, 0.6] for t in texts]   # 0.2 apart: a merge


async def merger(old, new):
    request = asyncio.get_running_loop().create_future()
    request.cancel()          # what a client does to its own request when its connection pool is closed
    return await request


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), Two(), merger=merger) as s:
        await s.remember(OLD)
        error = None
        try:
            async with asyncio.TaskGroup() as group:
                task = group.create_task(s.remember(NEW))
        except BaseException as e:
            error = e
        stats = await s.stats()
        history = await s.history(1)
        text = (await s.get(1))["text"]
    print("nobody cancelled the call; requests to cancel its task:", task.cancelling())
    print("expected: the failure of the merger reaches the caller as an error")
    print(f"got:      error={error!r}, task cancelled={task.cancelled()}, active={stats['active']}, "
          f"text={text!r}, history={history}")
    return 1 if error is None and task.cancelled() and text == OLD and stats["active"] == 1 else 0


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
sys.exit(code)
