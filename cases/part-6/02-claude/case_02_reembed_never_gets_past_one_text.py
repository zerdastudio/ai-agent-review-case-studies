"""One text the new embedder refuses stops every reembed at the same place: running it again never moves the rest."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import vector_memory as vm
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Main:
    model_id = "main@2"

    async def embed(self, texts, kind):
        return [[1.0, float(i + len(t))] for i, t in enumerate(texts)]


async def main(folder):
    facts = ["To be or not to be", "Deploys are frozen on Fridays", "The client pays in 30 days", "Metric units only"]
    new = HashingEmbedder(64)        # refuses only the first text: it has stop words alone, so a vector of zeros
    async with MemoryStore(os.path.join(folder, "m.db"), Main(), update_distance=0.0, merge_distance=1e-9) as s:
        for f in facts:
            await s.remember(f)
        for run in (1, 2, 3):
            try:
                print(f"reembed, run {run}: moved", await s.reembed(new, batch=1))
            except EmbeddingError as e:
                print(f"reembed, run {run}: EmbeddingError {str(e)[:90]}")
        spaces = (await s.stats())["by_model"]
    for f in facts[1:]:
        await EmbedderChain([new]).embed([f])      # each of the others can be embedded
    print("expected after running it again: the 3 memories that can be embedded are in", new.model_id)
    print("got:", spaces)
    return spaces.get(new.model_id, 0) < 3


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
