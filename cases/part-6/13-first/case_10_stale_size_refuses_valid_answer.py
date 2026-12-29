"""A size read before the embedder was asked refuses its answer, although no active memory has that size any more."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbeddingError, MemoryStore


class Emb:
    model_id = "small@native"

    def __init__(self, size):
        self.size, self.asked, self.go = size, asyncio.Event(), asyncio.Event()
        self.go.set()

    async def embed(self, texts, kind):
        self.asked.set()
        await self.go.wait()
        return [[1.0] * self.size for _ in texts]


def main(folder):
    async def go():
        path = os.path.join(folder, "m.db")
        async with MemoryStore(path, Emb(3)) as s:
            await s.remember("written by the backup")
        new = Emb(4)
        async with MemoryStore(path, new) as s:
            new.go.clear()
            task = asyncio.create_task(s.remember("a new fact"))
            await new.asked.wait()
            await s.forget(1)                 # the last memory with 3 numbers: the stamp is free
            print("in the file when the embedder answers:", await s.stats())
            new.go.set()
            try:
                result = await task
            except EmbeddingError as e:
                result = e
            print("got:", repr(result))
            print("stored after it:", (await s.stats())["active"])
            again = await s.remember("a new fact")
            print("the same call, made again:", again.op, again.model_id)
            return isinstance(result, EmbeddingError) and again.op == "add"
    print("expected: add, no active memory has the old size")
    return asyncio.run(go())


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
