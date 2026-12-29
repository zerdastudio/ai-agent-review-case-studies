"""recall fails with sqlite3.OperationalError on a file that can be read but not written."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


import sqlite3


async def main(folder):
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, Table({"base": at(0)})) as s:
        await s.remember("base")
    # another program holds the write lock (a backup, a database browser): the file can still be read
    other = sqlite3.connect(path)
    other.execute("BEGIN IMMEDIATE")
    try:
        async with MemoryStore(path, Table({"base": at(0)})) as s:
            print("get:", (await s.get(1))["text"], "| stats:", await s.stats())
            print("recall: expected the hit 'base' (or an error of the API table: ValueError, EmbeddingError)")
            try:
                print("recall: got", await s.recall("base"))
                return False
            except (ValueError, vm.EmbeddingError) as e:
                print("recall: got", repr(e))
                return False
            except sqlite3.OperationalError as e:
                print("recall: got", repr(e), "- the answer had been found, only the use counter could not be written")
                return True
    finally:
        other.rollback()
        other.close()


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
