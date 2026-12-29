import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm


class Fixed:
    def __init__(self, model_id, vector): self.model_id, self.vector, self.gate = model_id, vector, None
    async def embed(self, texts, kind):
        if self.gate:
            self.asked.set()
            await self.gate.wait()          # a slow answer
        return [self.vector for _ in texts]


async def go(tmp):
    path = os.path.join(tmp, "a.db")
    async with vm.MemoryStore(path, Fixed("small@native", [1.0, 0.0, 0.0])) as s:   # a backup wrote first, 3 numbers
        await s.remember("old fact")
    primary = Fixed("small@native", [0.0, 1.0, 0.0, 0.0])
    async with vm.MemoryStore(path, vm.EmbedderChain([primary, Fixed("backup@2", [1.0, 0.0])])) as s:
        primary.asked, primary.gate = asyncio.Event(), asyncio.Event()
        writing = asyncio.create_task(s.remember("new fact"))
        await primary.asked.wait()
        await s.forget(1)                   # no active memory has the backup's size any more
        print("active spaces when the primary answers, and before anything is written:", (await s.stats())["by_model"])
        primary.gate.set()
        d = await writing
        primary.gate = None
        print("expected: stamp small@native (the primary answered, and its size is free)")
        print("got     : stamp", d.model_id)
        again = await s.remember("new fact")
        print("the same fact again: expected update #2; got", again.op, f"#{again.memory_id}", (await s.stats())["by_model"])
        return d.model_id != "small@native"


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(bad)
