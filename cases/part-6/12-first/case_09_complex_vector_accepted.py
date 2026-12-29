"""The chain accepts a vector of complex numbers and drops their imaginary part instead of falling back."""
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
    import warnings
    import numpy as np
    warnings.simplefilter("ignore")

    class Broken:
        model_id = "complex@2"

        async def embed(self, texts, kind):
            return [np.array([0.1 + 5j, 0.2 - 7j]) for _ in texts]
    chain = vm.EmbedderChain([Broken(), vm.HashingEmbedder(8, name="backup")])
    vectors, stamp = await chain.embed(["fact"])
    print(f"expected: the backup answers; got: {stamp} {vectors}")
    return stamp == "complex@2"


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
