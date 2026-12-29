"""remember refuses a confidence inside 0-1 when it is a numpy float32."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
import numpy as np

async def main(tmp):
    bad = False
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder()) as m:
        for i, value in enumerate((np.float64(0.5), np.float32(0.5), np.int64(1))):
            print("confidence", repr(value), "- expected: add")
            try:
                print("  got:", (await m.remember(f"fact{i} number{i}", confidence=value)).op)
            except ValueError as e:
                print("  got: ValueError:", e); bad = True
        print("memories stored:", (await m.stats())["active"], "of 3")
    return bad

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
