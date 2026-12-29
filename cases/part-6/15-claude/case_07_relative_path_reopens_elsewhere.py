import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm


async def go(tmp):
    os.chdir(tmp)
    s = vm.MemoryStore("memory.db", vm.HashingEmbedder())
    await s.remember("the client pays in 30 days")
    os.mkdir("work")
    os.chdir("work")                        # the agent moves to another folder
    before = len(await s.recall("client pays"))
    await s.close()
    after = await s.recall("client pays")   # the same store, opened again
    again = await s.remember("the client pays in 30 days")
    await s.close()
    print("open, after the change of folder: hits", before)
    print("closed and opened again: expected 1 hit, got", len(after))
    print("the same fact again: expected update, got", again.op)
    print("files:", sorted(os.path.relpath(os.path.join(d, f), tmp) for d, _, fs in os.walk(tmp) for f in fs))
    return before == 1 and not after


home, tmp = os.getcwd(), tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    os.chdir(home)
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(bad)
