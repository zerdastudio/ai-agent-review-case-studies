"""A closed store with a relative path, used again after os.chdir, opens another, empty file."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

async def main(tmp):
    here = os.getcwd()
    a, b = os.path.join(tmp, "a"), os.path.join(tmp, "b"); os.mkdir(a); os.mkdir(b)
    try:
        os.chdir(a)
        m = MemoryStore("memory.db", HashingEmbedder())
        text = "The client pays invoices within 30 days."
        await m.remember(text)
        await m.close()
        os.chdir(b)                                        # the agent changes folder between two sessions
        hits = [h.text for h in await m.recall("client invoices")]
        await m.close()
    finally:
        os.chdir(here)
    print("expected: the same store opens again:", [text])
    print("got     :", hits, "| a second file was made:", os.path.exists(os.path.join(b, "memory.db")))
    return hits != [text]

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
