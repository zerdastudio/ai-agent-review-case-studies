import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import EmbeddingError, MemoryStore


class Model:
    """One stamp. It gave 2 numbers when the store was started, and gives 3 now."""
    model_id = "model@native"
    size = 2
    gate = None        # when set, the next call waits here, as a slow request does
    started = None

    async def embed(self, texts, kind):
        gate, self.gate = self.gate, None
        if gate is not None:
            self.started.set()
            await gate.wait()
        return [[1.0, float(len(t))] + [0.5] * (self.size - 2) for t in texts]


async def crossing(path, call):
    """`call` reads the sizes, asks the embedder, and a whole reembed (2 -> 3 numbers) ends before the reply."""
    m = Model()
    async with MemoryStore(path, m, update_distance=1e-6, merge_distance=2e-6) as s:
        await s.remember("invoices are paid monthly")
        m.size, gate, m.started = 3, asyncio.Event(), asyncio.Event()
        m.gate = gate
        task = asyncio.create_task(call(s))
        await m.started.wait()
        moved = await s.reembed(m)
        sizes = await s._known_dims()
        gate.set()
        try:
            got = await task
        except EmbeddingError as e:
            got = e
        again = await call(s)
        return moved, sizes, got, again


async def main(folder):
    bad = 0
    for name, call in (("recall", lambda s: s.recall("invoices")), ("remember", lambda s: s.remember("a new fact"))):
        moved, sizes, got, again = await crossing(os.path.join(folder, name + ".db"), call)
        print(f"{name}: reembed moved {moved}, sizes in the file when the embedder answers with 3 numbers: {sizes}")
        print("  expected: the answer has the size the stamp has in the store, so it is used")
        print(f"  got:      {got!r}")
        print(f"  the same call again: {again!r}")
        bad += isinstance(got, EmbeddingError) and sizes == {"model@native": 3}
    return bad

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
