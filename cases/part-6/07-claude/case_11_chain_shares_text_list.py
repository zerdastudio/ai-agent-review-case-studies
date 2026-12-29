"""The chain hands every embedder the same list: one that consumes it and then fails leaves the backup without texts."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

class Primary:
    """Sends the texts in batches, taking them off the list it was given; then the provider fails."""
    model_id = "primary@256"
    async def embed(self, texts, kind):
        while texts:
            batch = texts[:16]; del texts[:16]
            raise ConnectionError("provider unreachable")

class Backup(HashingEmbedder):
    got = None
    async def embed(self, texts, kind):
        self.got = list(texts)
        return await super().embed(texts, kind)

async def main(tmp):
    backup = Backup(256, name="backup")
    text = "The client pays invoices within 30 days."
    async with MemoryStore(os.path.join(tmp, "m.db"), EmbedderChain([Primary(), backup])) as m:
        print("expected: the healthy backup embeds the text, and it is added (or, at worst, EmbeddingError)")
        try:
            d = await m.remember(text)
            print("got     :", d.op, d.model_id); bad = False
        except EmbeddingError as e:
            print("got     : EmbeddingError", e); bad = False
        except Exception as e:
            print("got     :", repr(e)); bad = True
        print("texts the backup was asked for:", backup.got, "| memories stored:", (await m.stats())["active"])
    return bad

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
