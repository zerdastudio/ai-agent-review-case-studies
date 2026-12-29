import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table, and fails for a text it does not know."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go():
    out = {}
    pairs = {"Persian, zero-width non-joiner": ("\u0646\u0627\u0645\u0647\u200c\u0627\u06cc", "\u0646\u0627\u0645\u0647 \u0627\u06cc"),
             "soft hyphen inside a word": ("note\u00adbook", "note book")}
    for i, (name, (word, two)) in enumerate(pairs.items()):
        async with MemoryStore(os.path.join(TMP, f"{i}.db"), HashingEmbedder()) as s:
            await s.remember(two)
            d = await s.remember(word)
            out[name] = (d.op, d.distance, (await s.stats())["active"])
    return out

out = asyncio.run(go())
print("expected: one word, with no space or punctuation in it, is not the same as two words: add")
print("got:     ", out)
finish(any(op == "update" for op, _, _ in out.values()))
