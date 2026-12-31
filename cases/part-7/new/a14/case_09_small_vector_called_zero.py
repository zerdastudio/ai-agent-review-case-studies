"""A finite vector that is not zero in float32 is refused as 'one of zeros (in float32)', and the backup answers."""
import asyncio, os, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.dont_write_bytecode = True

import numpy as np
from vector_memory import EmbedderChain, MemoryStore


class Fixed:
    """Gives the same vector for every text."""
    def __init__(self, vector, model_id):
        self.vector, self.model_id = vector, model_id
    async def embed(self, texts, kind):
        return [list(self.vector) for _ in texts]


async def stamp_with(tmp, scale):
    chain = EmbedderChain([Fixed([3 * scale, 4 * scale], "primary@2"), Fixed([1.0, 0.0], "backup@2")])
    async with MemoryStore(os.path.join(tmp, f"{scale}.db"), chain) as s:
        d = await s.remember("fact")
        return (await s.get(d.memory_id))["model_id"]


tmp = tempfile.mkdtemp()
try:
    kept = np.asarray([3e-24, 4e-24], dtype=np.float32)
    print("the primary's vector as float32:", kept.tolist(), "| zeros in it:", int((kept == 0).sum()))
    control = asyncio.run(stamp_with(tmp, 1e-22))
    got = asyncio.run(stamp_with(tmp, 1e-24))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("control, the same direction at 1e-22: stamped", control)
print("expected: at 1e-24 stamped primary@2 too (finite, right size, not zero)")
print("got:      stamped", got)
defect = bool((kept != 0).all()) and control == "primary@2" and got != "primary@2"
print("DEFECT" if defect else "ok")
sys.exit(1 if defect else 0)
