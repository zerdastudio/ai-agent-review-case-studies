"""An id held as a numpy integer: the memory exists, but get/forget say it is unknown and history is empty."""
import asyncio
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    bad = False
    async with MemoryStore(folder + "/m.db", HashingEmbedder()) as s:
        a = (await s.remember("client pays invoices monthly")).memory_id
        await s.forget(a)
        b = (await s.remember("deploys frozen friday evening")).memory_id
        old, live = np.array([a, b])
        print("ids equal and with the same hash:", old == a and hash(old) == hash(a))
        got = len(await s.history(old))
        print(f"history({old!r}): expected {len(await s.history(a))} row, got {got}")
        bad |= got != 1
        for name in ("get", "forget"):
            try:
                await getattr(s, name)(live)
                print(f"{name}({live!r}): expected no error, got none")
            except KeyError as e:
                print(f"{name}({live!r}): expected no error (the memory exists), got KeyError: {e}")
                bad = True
        print("the memory in the file:", await s.get(b))
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
