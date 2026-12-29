"""reembed(embedder) with the `embedder` of the README's quick start, an EmbedderChain: AttributeError."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore, calibrate

async def go(d):
    path = os.path.join(d, "m.db")
    async with MemoryStore(path, HashingEmbedder(name="backup")) as s:
        await s.remember("invoices are paid within thirty days")
    embedder = EmbedderChain([HashingEmbedder(name="primary"), HashingEmbedder(name="backup")])
    await calibrate(embedder, paraphrases=[("red car", "red cars")], unrelated=[("red car", "blue sky")])  # takes it
    async with MemoryStore(path, embedder) as s:                                                       # takes it
        try:
            got = await s.reembed(embedder)
        except (ValueError, EmbeddingError) as e:
            got = f"promised error {type(e).__name__}"
        except Exception as e:
            got = e
        return got, (await s.stats())["by_model"]

d = tempfile.mkdtemp()
try:
    got, spaces = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: 1 memory changed, or one of the promised errors (ValueError, EmbeddingError)")
print(f"got: {got!r}; spaces {spaces}")
sys.exit(1 if isinstance(got, Exception) else 0)
