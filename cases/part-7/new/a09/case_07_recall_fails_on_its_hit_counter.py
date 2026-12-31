import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
import vector_memory

class Fixed:
    """A small offline embedder: a table from text to vector. An unknown text is a failed call."""
    def __init__(self, table, model_id="primary@2"):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

def finish(main):
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)

# recall on a file that cannot be written (here: another program holds the write lock) loses its answer.
def main(folder):
    path = os.path.join(folder, "m.db")
    async def go():
        async with MemoryStore(path, Fixed({"base": [1.0, 0.0]})) as s:
            await s.remember("base")
            other = sqlite3.connect(path)
            other.execute("BEGIN IMMEDIATE")      # readers are still welcome
            try:
                print("get while the other program writes:", (await s.get(1))["text"])
                print("expected from recall: the memory 'base' (or ValueError / EmbeddingError)")
                try:
                    print("got:", [h.text for h in await s.recall("base")])
                    return False
                except sqlite3.OperationalError as e:
                    print("got: sqlite3.OperationalError:", e)
                    return True
            finally:
                other.rollback()
                other.close()
    return asyncio.run(go())
finish(main)
