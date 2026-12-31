import asyncio, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as NS
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


def client(size):
    """A stand-in for the SDK client: an endpoint that gives `size` numbers whatever `dimensions` asks."""
    toy = HashingEmbedder(size)

    async def create(*, model, input, **kw):
        vectors = await toy.embed(input, "document")
        return NS(data=[NS(index=i, embedding=v) for i, v in enumerate(vectors)])
    return NS(embeddings=NS(create=create))


async def main(db):
    text = "the client pays invoices monthly"
    ignores = OpenAIEmbedder("m", dimensions=256, client=client(1024))   # does not support `dimensions`
    right = OpenAIEmbedder("m", dimensions=256, client=client(256))
    async with MemoryStore(db, EmbedderChain([ignores, right])) as s:
        d = await s.remember(text)
        size = (await s._db(lambda c: c.execute("SELECT dims FROM memories").fetchone()))[0]
    print("expected: 1024 numbers are not an answer for m@256: refused, the next embedder gives the 256")
    print(f"got: stamp {d.model_id} on a vector of {size} numbers")
    try:
        async with MemoryStore(db, right) as s:
            print("then, from an endpoint that does give 256:", [h.text for h in await s.recall(text)])
    except Exception as e:
        print("then an endpoint that does give 256 is the one refused:", e)
    return d.model_id == "m@256" and size != 256


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
