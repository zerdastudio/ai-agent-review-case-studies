import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
import warnings
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder

warnings.simplefilter("ignore")

class Broken:
    model_id = "broken@2"
    async def embed(self, texts, kind):
        return [np.array([complex(1, float("nan")), complex(0, 5)]) for _ in texts]

vectors, stamp = asyncio.run(EmbedderChain([Broken(), HashingEmbedder(8)]).embed(["hello"]))
print("expected: the reply holds a NaN and complex values: refused, hashing-bow@8 answers")
print(f"got:      {stamp} {vectors}")
sys.exit(1 if stamp == "broken@2" else 0)
