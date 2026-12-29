"""Forgetting a forgotten memory again adds its text to the history again."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore


def main(folder):
    async def go():
        async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64)) as s:
            await s.remember("client pays invoices monthly")
            await s.forget(1, "user asked")
            await s.forget(1)
            return await s.history(1), await s.stats()
    history, stats = asyncio.run(go())
    print("expected: 1 entry, the memory had one text and was marked once;", stats)
    print("got:", [(h["text"], h["reason"]) for h in history])
    return len(history) == 2


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
