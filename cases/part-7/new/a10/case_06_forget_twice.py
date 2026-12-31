import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Table:
    """A small embedder: a fixed vector for each text; `up = False` makes it fail."""
    def __init__(self, table, model_id):
        self.table, self.model_id, self.up = table, model_id, True

    async def embed(self, texts, kind):
        if not self.up:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def main(go):
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("the only text")
        await s.forget(1, "user asked")
        await s.forget(1, "clean-up")
        texts = [(h["text"], h["reason"]) for h in await s.history(1)]
    print("expected: the memory had one text, so history has it once: [('the only text', 'user asked')]")
    print("got:", texts)
    return len(texts) != 1

main(go)
