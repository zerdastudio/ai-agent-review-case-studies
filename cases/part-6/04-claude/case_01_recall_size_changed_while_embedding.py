import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import EmbedderChain, MemoryStore

# Two endpoints under one stamp: the primary gives 3 numbers, the backup 2. The store is empty when recall starts.
class Endpoint:
    model_id = "m"
    def __init__(self, dims):
        self.dims, self.up, self.gate, self.reached = dims, True, None, None
    async def embed(self, texts, kind):
        if not self.up:
            raise ConnectionError("down")
        if kind == "query" and self.gate is not None:
            gate, self.gate = self.gate, None
            self.reached.set()
            await gate.wait()
        return [[1.0] + [0.0] * (self.dims - 1) for _ in texts]

async def go(tmp):
    primary, backup = Endpoint(3), Endpoint(2)
    async with MemoryStore(f"{tmp}/m.db", EmbedderChain([primary, backup])) as s:
        gate, primary.reached = asyncio.Event(), asyncio.Event()
        primary.gate = gate
        call = asyncio.create_task(s.recall("fact"))
        await primary.reached.wait()          # the primary works on the query
        primary.up = False                    # its next call fails: the backup writes the first memory
        d = await s.remember("fact")
        primary.up = True
        gate.set()
        got = [h.text for h in await call]    # its search starts after the memory is in the file
        again = [h.text for h in await s.recall("fact")]
        print("in the file before the search starts:", d.op, repr(d.text), (await s.stats())["by_model"])
    print("expected from recall: ['fact'] (the 3-number answer refused, the backup asked)")
    print("got:", got, "| the same recall again:", again)
    return got == [] and again == ["fact"]

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
