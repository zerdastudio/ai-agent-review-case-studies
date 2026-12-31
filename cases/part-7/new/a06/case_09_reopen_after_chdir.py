import asyncio, atexit, logging, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.dont_write_bytecode = True
from vector_memory import HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
tmp = tempfile.mkdtemp()
atexit.register(shutil.rmtree, tmp, True)


async def main():
    first, second = os.path.join(tmp, "first"), os.path.join(tmp, "second")
    os.mkdir(first), os.mkdir(second)
    os.chdir(first)
    s = MemoryStore("memory.db", HashingEmbedder())   # the relative path of the README's quick start
    await s.remember("The client pays invoices within 30 days.")
    await s.close()
    os.chdir(second)                                  # the agent changes folder between two uses
    active = (await s.stats())["active"]
    await s.close()
    made = os.path.exists(os.path.join(second, "memory.db"))
    os.chdir(ROOT)
    print("expected: the same store opens again: 1 active memory, no second file")
    print(f"got: {active} active memories, a second memory.db was created: {made}")
    return int(active != 1 or made)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
