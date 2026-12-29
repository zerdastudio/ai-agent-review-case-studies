import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    here = os.getcwd()
    a, b = os.path.join(folder, "a"), os.path.join(folder, "b")
    os.mkdir(a), os.mkdir(b)
    try:
        os.chdir(a)
        s = MemoryStore("memory.db", HashingEmbedder(64))
        await s.remember("invoices paid monthly")
        await s.close()
        os.chdir(b)
        hits = await s.recall("invoices")
        await s.close()
        print("expected: the call after close opens the store again, and finds 1 memory")
        print(f"got: {len(hits)} memories; a new file was made in the other folder: {os.listdir(b)}")
        return not hits
    finally:
        os.chdir(here)

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
