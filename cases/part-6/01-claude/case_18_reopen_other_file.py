"""A store with a relative path, closed and used again after the program changed folder, opens another, empty file."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def go(work):
    s = MemoryStore("memory.db", HashingEmbedder())
    await s.remember("Deploys are frozen on Fridays.")
    await s.close()
    os.chdir(work)                              # the agent moves to a task's folder
    try:
        return (await s.stats())["active"], len(await s.recall("When are deploys frozen?"))
    finally:
        await s.close()

start, tmp = os.getcwd(), tempfile.mkdtemp()
try:
    os.mkdir(os.path.join(tmp, "task"))
    os.chdir(tmp)
    active, hits = asyncio.run(go(os.path.join(tmp, "task")))
    second = os.path.exists(os.path.join(tmp, "task", "memory.db"))
finally:
    os.chdir(start)
    shutil.rmtree(tmp)
print(f"the same store after close and a change of folder: expected 1 active memory and 1 hit, got {active} and {hits}")
print(f"a second memory.db was created: {second}")
sys.exit(1 if active != 1 else 0)
