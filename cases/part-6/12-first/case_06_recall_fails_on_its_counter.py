"""recall has its answer, then throws it away with sqlite3.OperationalError because the use counter cannot be written."""
import asyncio, logging, math, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(folder):
    import sqlite3
    path = os.path.join(folder, "m.db")
    e = Table({"o": at(0)})
    async with vm.MemoryStore(path, e) as s:
        await s.remember("o")
        print("recall, normally:", [h.text for h in await s.recall("o")])
        other = sqlite3.connect(path)                  # another program is writing
        other.execute("BEGIN IMMEDIATE")
        try:
            print("while another program writes: get ->", (await s.get(1))["text"], "| stats ->", await s.stats())
            t = time.time()
            try:
                got = [h.text for h in await s.recall("o")]
            except Exception as x:
                got = x
            print(f"expected: ['o'], or ValueError / EmbeddingError; got after {time.time() - t:.1f} s: {got!r}")
        finally:
            other.rollback()
            other.close()
    return isinstance(got, sqlite3.OperationalError)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
