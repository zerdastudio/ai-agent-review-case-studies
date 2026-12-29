"""The chain gives every embedder the same list: one that consumed it before failing leaves the backup nothing to embed."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import vector_memory as vm
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Batches:
    """Takes its batches off the list it is given, then the provider goes down."""
    model_id = "main@2"

    async def embed(self, texts, kind):
        while texts:
            batch = [texts.pop(0) for _ in range(min(64, len(texts)))]
            raise ConnectionError(f"provider unreachable, {len(batch)} texts not embedded")


async def main(folder):
    chain = EmbedderChain([Batches(), HashingEmbedder(64)])
    async with MemoryStore(os.path.join(folder, "m.db"), chain) as s:
        print("expected: add under hashing-bow@64 (the backup works), or EmbeddingError")
        try:
            got = await s.remember("The client pays within 30 days.")
            print("got:", got)
            bad = got.model_id != "hashing-bow@64"
        except EmbeddingError as e:
            print("got: EmbeddingError", e)
            bad = False
        except Exception as e:
            print("got:", repr(e))
            bad = True
        print("stats:", await s.stats())
    print("the chain alone, for one text:", await EmbedderChain([Batches(), HashingEmbedder(64)]).embed_from(["a fact"])
          if bad else "ok")
    return bad


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
