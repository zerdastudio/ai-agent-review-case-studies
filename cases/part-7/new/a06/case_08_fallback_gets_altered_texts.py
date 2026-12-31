import asyncio, atexit, logging, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.dont_write_bytecode = True
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
tmp = tempfile.mkdtemp()
atexit.register(shutil.rmtree, tmp, True)
TEXT = "The client pays invoices within 30 days."


class Prefixing:
    """Adds the prefix its model needs, in place; then its provider is down."""
    model_id = "main@256"

    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "passage title none content " + t
        raise ConnectionError("provider down")


class Batching:
    """Takes its batches off the list it was given; then its provider is down."""
    model_id = "main@256"

    async def embed(self, texts, kind):
        while texts:
            batch, texts[:] = texts[:8], texts[8:]
        raise ConnectionError("provider down")


class Working(HashingEmbedder):
    """The same prefix in place, and the provider answers."""
    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "passage " + t
        return await super().embed(texts, kind)


async def main():
    bad = 0
    async with MemoryStore(os.path.join(tmp, "a.db"), EmbedderChain([Prefixing(), HashingEmbedder()])) as s:
        await s.remember(TEXT)
    # the same file, read with the backup alone: the vector beside TEXT should be the backup's vector of TEXT
    async with MemoryStore(os.path.join(tmp, "a.db"), HashingEmbedder()) as s:
        hit = (await s.recall(TEXT))[0]
        again = await s.remember(TEXT)
    print("A. expected: the fallback embeds the text that is stored: distance 0.000 to itself, told again: update")
    print(f"   got: stored text {hit.text!r}, distance to itself {hit.distance:.3f}, told again: {again.op}")
    bad += hit.distance > 1e-3 or again.op != "update"

    async with MemoryStore(os.path.join(tmp, "b.db"), EmbedderChain([Batching(), HashingEmbedder()])) as s:
        print("B. expected: the fallback answers (add), or EmbeddingError")
        try:
            print("   got:", (await s.remember(TEXT)).op)
        except EmbeddingError as e:
            print("   got: EmbeddingError", e)
        except Exception as e:
            print(f"   got: {type(e).__name__}: {e}")
            bad += 1
    print("C. expected: calibrate measures an embedder that answers")
    try:
        result = await calibrate(Working(), paraphrases=[("red car", "red cars")], unrelated=[("red car", "blue sky")])
        print("   got:", result.report().splitlines()[-1])
    except Exception as e:
        print(f"   got: {type(e).__name__}: {e}")
        bad += 1
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
