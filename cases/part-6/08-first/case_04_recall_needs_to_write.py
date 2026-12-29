import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

import time
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


async def go(folder):
    path, bad = os.path.join(folder, "m.db"), 0
    text = "The client pays invoices within 30 days"
    async with MemoryStore(path, HashingEmbedder()) as s:
        await s.remember(text)

    async def ask(label):
        async with MemoryStore(path, HashingEmbedder()) as s:
            print(f"{label}: stats {(await s.stats())['active']} active, get(1) reads {(await s.get(1))['text']!r}")
            start = time.monotonic()
            try:
                hits = await s.recall("When does the client pay invoices?")
                print("  recall:", [h.text for h in hits])
                return 0
            except (ValueError, EmbeddingError) as e:
                print("  recall:", repr(e))
                return 0
            except sqlite3.OperationalError as e:
                print(f"  recall raised {e!r} after {time.monotonic() - start:.1f} s")
                return 1
    print("expected: recall, a read, returns the memory it found (or raises ValueError / EmbeddingError)")
    other = sqlite3.connect(path)
    other.execute("BEGIN IMMEDIATE")
    bad += await ask("another program is writing")
    other.rollback()
    other.close()
    os.chmod(path, 0o444)
    bad += await ask("read-only file")
    return 1 if bad else 0

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
sys.exit(code)
