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
    primary, backup = Table({"base": at(0), "similar": at(.2)}), Table({"base": at(0)}, "backup@2")

    async def merger(old, new):        # the old text already says it all, and the primary goes down
        primary.table = {}
        return old

    class During:
        def __init__(self, act): self.act = act
        async def rerank(self, query, documents):
            await self.act()
            return [1.0] * len(documents)

    async def go():
        async with vm.MemoryStore(os.path.join(tmp, "a.db"), vm.EmbedderChain([primary, backup]),
                                  merger=merger) as s:
            await s.remember("base")
            hits = await s.recall("base", reranker=During(lambda: s.remember("similar")))
            print("in the file :", await s.get(1), "history", len(await s.history(1)))
            print("expected    : [] (the merge moved the memory to backup@2)")
            print("got         :", hits)
            return bool(hits)
    return asyncio.run(go())


finish(main)
