import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64)) as s:
        bad = 0
        for name, call in (("remember(text, 0.9)", lambda: s.remember("invoices paid monthly", 0.9)),
                           ("recall(query, 5, 0.0)", lambda: s.recall("invoices", 5, 0.0))):
            try:
                await call()
                print(f"{name}: works, as the README signature says")
            except TypeError as e:
                print(f"{name}: expected to work, as the README signature says; got TypeError: {e}")
                bad += 1
        return bad

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
