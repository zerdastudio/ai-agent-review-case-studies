"""A vector of booleans is stored when its booleans are 0-d arrays, and an unrelated text is then lost."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import *


class Bits:
    """Answers with booleans: which numbers of the vector are above zero."""
    model_id = "bits"

    def __init__(self, wrap):
        self.wrap = wrap

    async def embed(self, texts, kind):
        return [[self.wrap(x) for x in (True, False, True)] for _ in texts]


async def go(d):
    refused = {}
    for name, wrap in (("bool", bool), ("np.bool_", np.bool_), ("0-d bool array", np.array),
                       ("0-d text array", lambda x: np.array("1.5" if x else "0"))):
        chain = EmbedderChain([Bits(wrap), HashingEmbedder(name="backup")])
        async with MemoryStore(os.path.join(d, name.replace(" ", "_") + ".db"), chain) as s:
            await s.remember("The client pays invoices")
            x = await s.remember("Deploys are frozen on Friday")
            refused[name] = x.model_id != "bits"
            print(f"{name:15} second fact: {x.op}, stamp {x.model_id}, text kept {x.text!r}")
    print("expected: all four refused, the backup answers, both facts added")
    print("got:      refused:", refused)
    return 0 if all(refused.values()) else 1
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
