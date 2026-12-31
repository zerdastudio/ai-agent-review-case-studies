"""A vector of numpy complex numbers is accepted, its imaginary half dropped: a different fact is lost as an update."""
import asyncio, logging, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
from vector_memory.embedders import EmbeddingError

warnings.simplefilter("ignore")
logging.disable(logging.CRITICAL)
A, B = "deploys are frozen on fridays", "the client pays within thirty days"


class Broken:
    """A primary that answers with complex numbers: numpy's, or Python's own."""
    model_id = "broken@2"

    def __init__(self, numpy_type):
        self.numpy_type = numpy_type

    async def embed(self, texts, kind):
        rows = [[1 + 5j, 1 + 0j] if t == A else [1 - 5j, 1 + 0j] for t in texts]
        return [np.array(r) for r in rows] if self.numpy_type else rows


async def run(path, numpy_type):
    chain = EmbedderChain([Broken(numpy_type), HashingEmbedder(64, name="backup")])
    async with MemoryStore(path, chain) as m:
        first, second = await m.remember(A), await m.remember(B)
        texts = [(await m.get(i))["text"] for i in sorted({first.memory_id, second.memory_id})]
        return first.model_id, second.op, second.distance, texts


folder = tempfile.mkdtemp()
try:
    python = asyncio.run(run(os.path.join(folder, "a.db"), False))
    numpy_ = asyncio.run(run(os.path.join(folder, "b.db"), True))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("Python complex values:", python)
print("numpy complex values: ", numpy_)
print("expected: both refused, the backup answers (backup@64) and both facts are stored")
bad = numpy_[0] != "backup@64" or B not in numpy_[3]
print(f"got: stamp {numpy_[0]}, second fact: {numpy_[1]}, stored texts {numpy_[3]}")
sys.exit(1 if bad else 0)
