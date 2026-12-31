"""A relative path is resolved again at every open: after a chdir, the call that reopens the store opens another,
empty file, and the memories are not there."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")))
from vector_memory import HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)


async def main(folder):
    for d in ("one", "two"):
        os.mkdir(os.path.join(folder, d))
    os.chdir(os.path.join(folder, "one"))
    store = MemoryStore("memory.db", HashingEmbedder())
    await store.remember("alpha beta gamma")
    await store.close()
    os.chdir(os.path.join(folder, "two"))
    active = (await store.stats())["active"]          # "a call made after `close` opens it again"
    second = os.path.exists("memory.db")
    await store.close()
    print(f"expected the same store object to reopen its file with 1 memory; got {active} active, "
          f"second file created: {second}")
    return active != 1

folder, before = tempfile.mkdtemp(), os.getcwd()
try:
    bad = asyncio.run(main(folder))
finally:
    os.chdir(before)
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
