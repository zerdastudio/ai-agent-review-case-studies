"""The path is resolved again at every opening: after a change of folder, a closed store reopens as another, empty file."""
import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)


async def main():
    start, d = os.getcwd(), tempfile.mkdtemp()
    try:
        one, two = os.path.join(d, "one"), os.path.join(d, "two")
        os.mkdir(one), os.mkdir(two)
        os.chdir(one)
        store = MemoryStore("memory.db", HashingEmbedder())
        await store.remember("the client pays monthly")
        os.chdir(two)
        still_open = [h.text for h in await store.recall("client pays")]
        await store.close()
        got = [h.text for h in await store.recall("client pays")]      # opens it again
        op = (await store.remember("the client pays monthly")).op
        await store.close()
        files = sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs)
        print(f"after the change of folder, still open: {still_open}")
        print(f"expected after close and a new call: {still_open}, and 'update' for the same fact")
        print(f"got: {got}, and {op!r}; files: {files}")
        bad = got != still_open or op != "update"
        print("DEFECT" if bad else "ok")
        return 1 if bad else 0
    finally:
        os.chdir(start)
        shutil.rmtree(d, ignore_errors=True)

sys.exit(asyncio.run(main()))
