"""remember and recall take the sizes of the file before they ask the embedder. If a reembed changes the size of the stamp
while the embedder is answering, the right size (the one now in the file) is refused, and nobody asks again."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbeddingError, MemoryStore
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


class Model:
    model_id = "model@native"

    def __init__(self, size):
        self.size, self.gate, self.asked = size, None, asyncio.Event()

    async def embed(self, texts, kind):
        if self.gate is not None:
            self.asked.set()
            await self.gate.wait()          # a slow answer
        return [[1.0] + [0.5] * (self.size - 1) for _ in texts]


async def attempt(call):
    try:
        return await call
    except Exception as e:
        return e


async def one(name, call):
    model = Model(3)
    async with MemoryStore(os.path.join(TMP, name + ".db"), model) as s:
        await s.remember("a fact")
        model.size, model.gate = 4, asyncio.Event()       # the endpoint now gives 4 numbers
        task = asyncio.create_task(attempt(call(s)))
        await model.asked.wait()
        await s.reembed(Model(4))                         # the file is repaired while the answer is on its way
        model.gate.set()
        got = await task
        dims = await s._db(lambda c: c.execute("SELECT DISTINCT dims FROM memories").fetchall())
        return got, dims, await attempt(call(s))


async def main():
    return (await one("w", lambda s: s.remember("a fact")), await one("r", lambda s: s.recall("a fact")))

try:
    results = asyncio.run(main())
finally:
    shutil.rmtree(TMP, ignore_errors=True)
bad = False
for name, (got, dims, again) in zip(("remember", "recall"), results):
    print(f"{name}: sizes in the file when the 4-number answer arrives: {dims}")
    print("  expected: accepted, as the same call right after is:", again)
    print("  got     :", repr(got))
    bad |= isinstance(got, EmbeddingError) and dims == [(4,)] and not isinstance(again, Exception)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
