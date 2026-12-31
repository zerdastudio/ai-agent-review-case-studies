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
    """recall() while another program holds the write lock of the file (a backup, a DB browser): a read must work."""
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember("The client pays invoices within 30 days.")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")
        try:
            print("get() meanwhile:", (await s.get(1))["text"])
            print("expected: recall returns [#1], or one of the promised ValueError / EmbeddingError / StoreClosed")
            try:
                hits = await s.recall("client invoices")
                print("got:", [(h.id, h.text) for h in hits])
                return [h.id for h in hits] != [1]
            except (ValueError, EmbeddingError, StoreClosed) as e:
                print("got a promised error:", repr(e))
                return False
            except sqlite3.OperationalError as e:
                print("got:", repr(e), "(the search had found the memory; only the hits counter could not be written)")
                return True
        finally:
            other.rollback()
            other.close()

main(go)
