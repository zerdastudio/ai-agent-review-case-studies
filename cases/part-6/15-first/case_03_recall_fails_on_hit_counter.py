import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    """An embedder of our own: a table of vectors."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(main):
    tmp = tempfile.mkdtemp()
    try:
        bad = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


def main(tmp):
    path = os.path.join(tmp, "a.db")

    async def go():
        async with vm.MemoryStore(path, vm.HashingEmbedder()) as s:
            await s.remember("the client pays in 30 days")
            other = sqlite3.connect(path)        # another program (a backup, a DB browser) holds the write lock
            other.execute("BEGIN IMMEDIATE")
            print("get, a read, works meanwhile:", (await s.get(1))["text"])
            print("expected: recall returns the memory (documented errors: ValueError, EmbeddingError)")
            try:
                print("got     :", await s.recall("client pays"))
                return False
            except sqlite3.OperationalError as e:
                print("got     : sqlite3.OperationalError:", e)
                return True
            finally:
                other.rollback()
                other.close()
    return asyncio.run(go())


finish(main)
