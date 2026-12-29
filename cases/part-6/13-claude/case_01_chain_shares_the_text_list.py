"""The chain hands the SAME list of texts to every embedder and counts the answer against it."""
import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


class Batching:
    """A primary that takes its texts off the list batch by batch; the provider is down."""
    model_id = "primary@64"

    async def embed(self, texts, kind):
        while texts:
            batch = [texts.pop(0)]
            raise ConnectionError(f"provider down, {len(batch)} text not embedded")


async def main(folder):
    bad = False
    chain = EmbedderChain([Batching(), HashingEmbedder(64)])
    vectors, stamp = await chain.embed(["alpha fact", "beta fact", "gamma fact"])
    right = await HashingEmbedder(64).embed(["alpha fact", "beta fact", "gamma fact"], "document")
    print(f"chain, 3 texts, primary down: expected 3 vectors, the first of 'alpha fact'; got {len(vectors)}, "
          f"first is of 'alpha fact': {vectors[0] == right[0]}, of 'beta fact': {vectors[0] == right[1]}")
    bad |= vectors != right
    async with MemoryStore(str(folder / "m.db"), chain) as store:
        try:
            got = (await store.remember("the client pays monthly")).op
        except Exception as e:
            got = repr(e)
        print("remember, primary down: expected 'add' by the fallback (or EmbeddingError); got", got)
        print("stored:", (await store.stats())["active"])
        bad |= got != "add"
    return bad

folder = Path(tempfile.mkdtemp())
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(bad)
