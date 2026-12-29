import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    """An embedder of our own: a table of vectors."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(main):
    tmp = tempfile.mkdtemp()
    try:
        bad = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


def main(tmp):
    class Primary:                       # 4 numbers; the backup that wrote first gave 3 under the same stamp
        model_id = "small@native"
        def __init__(self): self.gate = None
        async def embed(self, texts, kind):
            if kind == vm.QUERY and self.gate:
                self.asked.set()
                await self.gate.wait()   # a slow answer
            return [[1.0, 0.0, 0.0, 0.0] for _ in texts]

    async def go():
        path = os.path.join(tmp, "a.db")
        async with vm.MemoryStore(path, Table({"fact": [1.0, 0.0, 0.0]}, "small@native")) as s:
            await s.remember("fact")
        primary = Primary()
        async with vm.MemoryStore(path, primary) as s:
            primary.asked, primary.gate = asyncio.Event(), asyncio.Event()
            asking = asyncio.create_task(s.recall("fact"))
            await primary.asked.wait()
            print("reembed, while the query is being embedded, moved:", await s.reembed(primary))
            conn = sqlite3.connect(path)
            print("sizes in the file now:", conn.execute("SELECT model_id, dims FROM memories").fetchall())
            conn.close()
            primary.gate.set()
            print("expected: a hit (the query has 4 numbers, and so has the memory)")
            try:
                print("got     :", await asking)
                bad = False
            except vm.EmbeddingError as e:
                print("got     : EmbeddingError:", e)
                bad = True
            primary.gate = None
            print("the same recall again:", [h.text for h in await s.recall("fact")])
            return bad
    return asyncio.run(go())


finish(main)
