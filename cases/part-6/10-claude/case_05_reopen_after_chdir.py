"""A store with a relative path, closed, reopens another (new, empty) file if the working directory has changed."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore

async def go():
    s = MemoryStore("memory.db", HashingEmbedder())      # as in the README's quick start
    await s.remember("Deploys are frozen on Fridays")
    os.mkdir("work")
    os.chdir("work")
    still_open = [h.text for h in await s.recall("deploys frozen")]
    await s.close()
    reopened = [h.text for h in await s.recall("deploys frozen")]    # "a call made after close opens it again"
    stats = await s.stats()
    await s.close()
    return still_open, reopened, stats

d, home = tempfile.mkdtemp(), os.getcwd()
try:
    os.chdir(d)
    still_open, reopened, stats = asyncio.run(go())
    files = sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs)
finally:
    os.chdir(home)
    shutil.rmtree(d)
print("expected: the call after close opens the same store: ['Deploys are frozen on Fridays'], one file")
print(f"got: before close {still_open}; after close {reopened}, {stats}; files {files}")
sys.exit(1 if still_open and not reopened else 0)
