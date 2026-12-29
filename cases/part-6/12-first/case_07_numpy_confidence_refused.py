"""A confidence inside 0-1 is refused as 'not a number from 0 to 1' when it is a numpy float32 or integer."""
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
    import numpy as np
    bad = False
    async with vm.MemoryStore(os.path.join(folder, "m.db"), Table({"o": at(0)})) as s:
        for c in (np.float64(.5), np.float32(.5), np.int64(1)):
            try:
                got = (await s.remember("o", confidence=c)).op
            except ValueError as x:
                got, bad = f"ValueError: {x}", True
            print(f"confidence={c!r}: expected add or update, got {got}")
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
