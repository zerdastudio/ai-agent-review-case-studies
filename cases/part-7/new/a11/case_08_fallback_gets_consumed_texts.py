"""The chain hands every embedder the same list: one that consumes it and fails leaves the fallback fewer texts,
and the count check, made on that same list, lets the short answer through."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)


class Batching:
    """Sends its texts one by one, taking them off the list; the provider fails after `good` of them."""
    model_id = "batching@256"

    def __init__(self, good):
        self.good = good

    async def embed(self, texts, kind):
        out, inner = [], HashingEmbedder()
        while texts:
            part = [texts.pop(0)]
            if len(out) == self.good:
                raise ConnectionError("rate limited")
            out += await inner.embed(part, kind)
        return out


async def main(folder):
    bad = False
    texts = ["alpha beta", "gamma delta", "omega sigma"]
    vectors, stamp = await EmbedderChain([Batching(1), HashingEmbedder(name="backup")]).embed(list(texts))
    right = await HashingEmbedder().embed(texts, "document")
    print(f"chain: expected 3 vectors for 3 texts from the backup, got {len(vectors)} from {stamp}")
    if vectors != right:
        print("  the first vector describes text number", right.index(vectors[0]) + 1 if vectors else None)
        bad = True
    async with MemoryStore(os.path.join(folder, "m.db"),
                           EmbedderChain([Batching(0), HashingEmbedder(name="backup")])) as store:
        try:
            got = (await store.remember("alpha beta gamma")).op
        except Exception as e:
            got = f"{type(e).__name__}: {e}"
        active = (await store.stats())["active"]
        print(f"remember: expected add through the healthy backup, got {got}; active memories: {active}")
        bad |= got != "add" or active != 1
    return bad

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
