"""A known id, given as a numpy integer, is "unknown": get and forget raise KeyError, history comes back empty."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
import vector_memory as vm
logging.disable(logging.CRITICAL)


async def go(folder):
    async def merger(old, new):
        return old + " " + new
    async with vm.MemoryStore(os.path.join(folder, "m.db"), vm.HashingEmbedder(), update_distance=.01,
                              merge_distance=.9, merger=merger) as s:
        await s.remember("client pays monthly")
        assert (await s.remember("client pays euros")).op == "merge"
        [i] = np.array([h.id for h in await s.recall("client")])     # ids kept in an array
        assert i == 1
        plain, got = await s.history(1), await s.history(i)
        errors = []
        for call in (s.get, s.forget):
            try:
                await call(i)
                errors.append("ok")
            except Exception as e:
                errors.append(repr(e))
        return plain, got, errors, (await s.get(1))["status"]


folder = tempfile.mkdtemp()
try:
    plain, got, errors, status = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("expected: the same history as history(1):", [h["text"] for h in plain])
print("got: history ->", got, "| get, forget ->", errors, "| status in the file:", status)
bad = bool(plain) and got == [] and all("KeyError" in e for e in errors)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
