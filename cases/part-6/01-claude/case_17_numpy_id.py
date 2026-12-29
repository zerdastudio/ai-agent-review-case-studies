"""An id that is a numpy integer (from an array of ids) names a memory that exists: `get` and `forget` say it is unknown,
and `history` says, without an error, that it never had another text."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def attempt(call):
    try:
        return await call
    except Exception as e:
        return repr(e)


async def go(path):
    async def merger(old, new):
        return new
    async with MemoryStore(path, HashingEmbedder(), update_distance=0.01, merge_distance=0.6, merger=merger) as s:
        await s.remember("The client pays invoices within 30 days")
        d = await s.remember("The client pays invoices within 30 days by transfer")
        assert d.op == "merge"
        [same] = np.array([d.memory_id])
        assert same == d.memory_id
        out = {}
        for name, i in (("int", d.memory_id), ("numpy", same)):
            h, g = await attempt(s.history(i)), await attempt(s.get(i))
            out[name] = ([x["text"] for x in h], g if isinstance(g, str) else g["text"])
        out["forget"] = await attempt(s.forget(same)), (await s.get(1))["status"]
        return out

tmp = tempfile.mkdtemp()
try:
    out = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print("expected history and get:", out["int"])
print("got with the numpy id:   ", out["numpy"])
print("forget with the numpy id: expected (None, 'forgotten'), got", out["forget"])
sys.exit(1 if out["numpy"][0] != out["int"][0] else 0)   # an error would be honest; an empty history is not
