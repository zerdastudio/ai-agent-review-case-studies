"""recall fails with sqlite3.OperationalError on a file that cannot be written, because of its use counter."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import sqlite3
from vector_memory import HashingEmbedder, MemoryStore


def main(folder):
    path = os.path.join(folder, "m.db")

    async def read_elsewhere():      # another program is in the middle of reading the file
        async with MemoryStore(path, HashingEmbedder(64)) as s:
            other = sqlite3.connect(path)
            other.execute("BEGIN")
            other.execute("SELECT * FROM memories").fetchone()
            try:
                return await s.recall("client pays invoices")
            except sqlite3.OperationalError as e:
                return e
            finally:
                other.close()

    async def go():
        async with MemoryStore(path, HashingEmbedder(64)) as s:
            await s.remember("client pays invoices monthly")
        os.chmod(path, 0o444)
        os.chmod(folder, 0o555)
        try:
            async with MemoryStore(path, HashingEmbedder(64)) as s:
                print("opened read-only: get ->", (await s.get(1))["text"], "| stats ->", await s.stats())
                try:
                    print("recall ->", await s.recall("client pays invoices"))
                except sqlite3.OperationalError as e:
                    return e
        finally:
            os.chmod(folder, 0o755)
    error = asyncio.run(go())
    os.chmod(path, 0o644)
    print("expected: the closest memory (or ValueError / EmbeddingError, the only errors in the table)")
    print("got:", repr(error))
    print("while another program reads the file, recall ->", repr(asyncio.run(read_elsewhere())))
    return error is not None


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
