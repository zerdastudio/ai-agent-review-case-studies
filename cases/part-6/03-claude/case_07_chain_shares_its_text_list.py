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


class Drains:
    """Sends the texts in small batches, taking them off the list it was given; then the provider goes down."""
    model_id = "main@2"
    async def embed(self, texts, kind):
        while texts:
            batch = [texts.pop(0) for _ in range(min(8, len(texts)))]
            raise ConnectionError("provider down")


class Prefixes:
    """Adds the prefix its model wants (as E5 models do) to the list it was given; then the provider goes down."""
    model_id = "main@2"
    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "passage: " + t
        raise ConnectionError("provider down")


async def go(primary, name):
    async with MemoryStore(os.path.join(TMP, name), EmbedderChain([primary, HashingEmbedder()])) as s:
        try:
            await s.remember("red apples")
        except Exception as e:
            return repr(e), (await s.stats())["active"]
        s.chain = EmbedderChain([HashingEmbedder()])          # the same text, as the backup alone sees it
        return round((await s.recall("red apples"))[0].distance, 3), (await s.stats())["active"]

drained, prefixed = asyncio.run(go(Drains(), "1.db")), asyncio.run(go(Prefixes(), "2.db"))
print("expected: the backup embeds the text that was given: 1 memory, at distance 0.0 from its own text, both times")
print("got:      primary that empties the list:", drained)
print("          primary that adds a prefix:   ", prefixed)
finish(drained[1] == 0 or prefixed[0] > 0.01)
