"""A write that waited behind a reembed keeps a refusal decided on sizes that are no longer in the file."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


async def main(folder):
    old = Table({"fact": [1.0, 0.0]}, "main")
    primary = Table({"fact": [1.0, 0.0, 0.0]}, "main")          # the same stamp now gives 3 numbers
    backup = Table({"fact": [1.0, 0.0]}, "backup")
    path = os.path.join(folder, "m.db")
    async with MemoryStore(path, old) as s:
        await s.remember("fact")

    reached, go = asyncio.Event(), asyncio.Event()

    class Slow(Table):
        async def embed(self, texts, kind):
            reached.set()
            await go.wait()
            return await super().embed(texts, kind)

    async with MemoryStore(path, EmbedderChain([primary, backup])) as s:
        moving = asyncio.create_task(s.reembed(Slow(primary.table, "main")))
        await reached.wait()
        writing = asyncio.create_task(s.remember("fact"))       # asks the chain now, writes after the reembed
        await asyncio.sleep(0.3)
        go.set()
        moved, decision = await moving, await writing
        stats = await s.stats()
        after = [(h.id, h.text) for h in await s.recall("fact")]
        again = await s.remember("fact")
    print("reembed moved", moved, "memory to 3 numbers BEFORE the write was decided")
    print("the primary answers, with the size its stamp has: remember again ->", again.op, again.model_id)
    print("expected the waiting copy of the fact: update of #1 under main")
    print("got:", decision.op, f"#{decision.memory_id}", "under", decision.model_id, "| spaces:", stats["by_model"])
    print("recall('fact') sees", after)
    return again.op == "update" and again.model_id == "main" and decision.op == "add"


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
