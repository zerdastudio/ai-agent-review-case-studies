"""A store with a relative path, closed and used again after os.chdir, opens another (new, empty) file."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    os.mkdir(os.path.join(folder, "work"))
    os.chdir(folder)
    s = MemoryStore("memory.db", HashingEmbedder())
    await s.remember("The client pays late")
    await s.close()
    os.chdir("work")
    active = (await s.stats())["active"]
    again = await s.remember("The client pays late")
    await s.close()
    files = sorted(os.path.relpath(os.path.join(d, f), folder) for d, _, fs in os.walk(folder) for f in fs)
    print("expected: the same store opens again: 1 active, then update, in one file")
    print(f"got:      {active} active, then {again.op}, files: {files}")
    return active != 1 or again.op != "update"

start, folder = os.getcwd(), tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    os.chdir(start)
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
