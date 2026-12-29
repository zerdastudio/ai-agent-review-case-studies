"""Forgetting a forgotten memory writes its text in the history again."""
import asyncio, logging, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def main(folder):
    async def go():
        async with vm.MemoryStore(os.path.join(folder, "m.db"), vm.HashingEmbedder()) as s:
            await s.remember("the client pays")
            await s.forget(1, "wrong")
            await s.forget(1)
            return await s.history(1)
    h = [(x["text"], x["reason"]) for x in asyncio.run(go())]
    print("expected: one entry, the only text this memory had")
    print("got:", h)
    return len(h) == 2


folder = tempfile.mkdtemp()
try:
    bad = main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
