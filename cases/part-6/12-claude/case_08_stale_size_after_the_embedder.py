"""The sizes used to accept an answer are read before the embedder is asked: after a reembed that ended meanwhile,
the right answer is refused and the size that the file no longer has is the one required."""
import asyncio, logging, os, shutil, sqlite3, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, MemoryStore

logging.disable(logging.CRITICAL)
FACT = "the client pays monthly"


class Model:
    """Always the same direction, `size` numbers. With a gate, the answer waits for it."""
    def __init__(self, model_id, size):
        self.model_id, self.size, self.gate, self.asked = model_id, size, None, asyncio.Event()

    async def embed(self, texts, kind):
        self.asked.set()
        if self.gate is not None:
            await self.gate.wait()
        return [[1.0] + [0.0] * (self.size - 1) for _ in texts]


async def crossing(path, call):
    main, backup = Model("m", 4), Model("backup", 2)
    chain = EmbedderChain([main, backup] if call == "remember" else [main])
    async with MemoryStore(path, chain) as store:
        await store.remember(FACT)
        main.size, main.gate = 8, asyncio.Event()          # the endpoint now gives 8 numbers, slowly
        main.asked.clear()
        task = asyncio.create_task(getattr(store, call)(FACT))
        await main.asked.wait()
        await store.reembed(Model("m", 8))                 # starts and ends while the call waits for its vector
        with sqlite3.connect(path) as c:
            sizes = c.execute("SELECT model_id, dims FROM memories").fetchall()
        c.close()
        main.gate.set()
        try:
            r = await task
            got = (r.op, r.model_id) if call == "remember" else [h.text for h in r]
        except Exception as e:
            got = f"{type(e).__name__}: {e}"
        r = await getattr(store, call)(FACT)               # the same call, the same vector, asked again
        again = (r.op, r.model_id) if call == "remember" else [h.text for h in r]
        return sizes, got, again, (await store.stats())["by_model"]


async def main():
    d = tempfile.mkdtemp()
    try:
        bad = False
        for call, expected in (("recall", [FACT]), ("remember", ("update", "m"))):
            sizes, got, again, spaces = await crossing(os.path.join(d, call + ".db"), call)
            print(f"{call}: in the file when the vector of 8 numbers arrives: {sizes}")
            print(f"  expected: {expected}\n  got:      {got}\n  the same call again: {again}; spaces: {spaces}")
            bad |= got != expected
        print("DEFECT" if bad else "ok")
        return 1 if bad else 0
    finally:
        shutil.rmtree(d, ignore_errors=True)

sys.exit(asyncio.run(main()))
