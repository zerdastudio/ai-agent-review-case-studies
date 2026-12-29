"""An endpoint that ignores `dimensions` gets its vectors stored under a stamp that names another size, and the right ones are refused afterwards."""
import asyncio, logging, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


class Client:
    """An OpenAI-compatible endpoint; `ignores`: it does not know the `dimensions` parameter and gives 8 numbers."""
    def __init__(self, ignores):
        self.ignores, self.embeddings = ignores, self

    async def create(self, *, model, input, dimensions=None):
        n = 8 if self.ignores else dimensions
        return types.SimpleNamespace(data=[types.SimpleNamespace(index=i, embedding=[1.0] * n) for i in range(len(input))])


def main(folder):
    import sqlite3
    path = os.path.join(folder, "m.db")
    wrong, right = (vm.OpenAIEmbedder("m", dimensions=4, client=Client(x)) for x in (True, False))

    async def go():
        async with vm.MemoryStore(path, wrong) as s:
            try:
                d = await s.remember("a fact")
            except vm.EmbeddingError as e:
                return None, f"refused: {e}"
        async with vm.MemoryStore(path, right) as s:
            try:
                return d.model_id, (await s.remember("another fact")).op
            except vm.EmbeddingError as e:
                return d.model_id, f"EmbeddingError: {e}"
    stamp, later = asyncio.run(go())
    conn = sqlite3.connect(path)
    rows = conn.execute("SELECT model_id, dims FROM memories").fetchall()
    conn.close()
    print("expected: a vector of 8 numbers is not stored under the stamp m@4")
    print("got: in the file (stamp, size):", rows)
    print("then, the endpoint that does give 4 numbers:", later)
    return ("m@4", 8) in rows


folder = tempfile.mkdtemp()
try:
    bad = main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
