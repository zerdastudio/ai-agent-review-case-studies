"""An embedder that works on the list it is given (consumes it by batches, or prefixes it) breaks the next one."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

import sqlite3
import numpy as np
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

TEXT = "The client pays invoices within 30 days."


class Consumes(HashingEmbedder):
    """Takes the texts off the list by batches, then the provider fails."""
    async def embed(self, texts, kind):
        while texts:
            batch = [texts.pop(0) for _ in range(min(8, len(texts)))]
        raise ConnectionError("provider unreachable")


class Prefixes(HashingEmbedder):
    """Writes the prefix its own model wants, then the provider fails."""
    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "passage represent retrieval: " + t
        raise ConnectionError("provider unreachable")


async def attempt(folder, primary):
    backup = HashingEmbedder(64, name="backup")
    path = os.path.join(folder, type(primary).__name__ + ".db")
    async with MemoryStore(path, EmbedderChain([primary, backup])) as s:
        try:
            d = await s.remember(TEXT)
        except EmbeddingError as e:
            return f"EmbeddingError: {e}", False
        except Exception as e:
            return f"raised {type(e).__name__}: {e}; memories stored: {(await s.stats())['active']}", True
    db = sqlite3.connect(path)
    stored = np.frombuffer(db.execute("SELECT vector FROM memories").fetchone()[0], dtype=np.float32)
    db.close()
    right = np.array((await backup.embed([TEXT], "document"))[0])
    distance = float(1 - stored @ right)
    return f"{d.op} by {d.model_id}, stored vector at {distance:.3f} from the vector of the stored text", distance > 1e-3


async def go(folder):
    print("expected, both times: add by backup@64, stored vector at 0.000 from the vector of the stored text")
    bad = False
    for primary in (Consumes(64, name="primary"), Prefixes(64, name="primary")):
        got, wrong = await attempt(folder, primary)
        print(f"{type(primary).__name__}: {got}")
        bad |= wrong
    return int(bad)

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("exit", code)
sys.exit(code)
