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
    import array
    import warnings
    import numpy as np
    warnings.simplefilter("ignore")
    raw = array.array("f", [0.6, 0.8]).tobytes()
    replies = {"complex numbers": np.array([[0.6 + 5j, 0.8 - 9j]]),
               "raw bytes as bytes (control)": [raw],
               "raw bytes as a memoryview": [memoryview(raw)]}

    class Fixed:
        model_id = "primary@2"
        def __init__(self, reply): self.reply = reply
        async def embed(self, texts, kind): return self.reply

    async def go():
        got = {}
        for name, reply in replies.items():
            chain = vm.EmbedderChain([Fixed(reply), Table({"fact": at(0)}, "backup@2")])
            vectors, stamp = await chain.embed(["fact"])
            got[name] = stamp
            print(f"{name}: expected backup@2 to answer; got {stamp} {vectors[0]}")
        return got
    got = asyncio.run(go())
    return any(stamp != "backup@2" for stamp in got.values())


finish(main)
