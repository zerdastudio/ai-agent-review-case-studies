import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    bad = 0
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64)) as s:
        await s.remember("invoices paid monthly")
        await s.forget(1, "first")
        i = np.array([1])[0]
        print("history(1):", len(await s.history(1)), "text; expected the same for", repr(i))
        got = await s.history(i)
        print("got:", got)
        bad += not got
        for name in ("get", "forget"):
            try:
                await getattr(s, name)(i)
                print(name, "works")
            except KeyError as e:
                print(f"{name}({i!r}): expected the memory, got KeyError (unknown id)")
                bad += 1
    return bad

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
