import asyncio, atexit, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.dont_write_bytecode = True
from vector_memory import EmbedderChain, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
tmp = tempfile.mkdtemp()
atexit.register(shutil.rmtree, tmp, True)
DB = os.path.join(tmp, "m.db")


class Table:
    """A small offline embedder: fixed vectors by text."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, (1 - (1 - d) ** 2) ** 0.5]


async def merger(old, new):
    return old + " + " + new


async def main():
    e = Table({"o": at(0), "dup": at(0.2), "p1": at(0.1), "p2": at(0.3), "u": at(0.8), "o + p2": at(0.1)})
    groups = dict(duplicates=[("o", "dup")], paraphrases=[("o", "p1"), ("o", "p2")], unrelated=[("o", "u")])
    ops = {}
    for i, (text, allowed) in enumerate({"dup": ["update"], "p1": ["update", "merge"], "p2": ["update", "merge"],
                                         "u": ["add"]}.items()):
        async with MemoryStore(f"{DB}{i}", e, update_distance=0.25, merge_distance=0.5, merger=merger) as s:
            await s.remember("o")
            ops[text] = (await s.remember(text)).op
            assert ops[text] in allowed, (text, ops[text])
    print("the store with update 0.25, merge 0.5 decides as the README table asks for every pair:", ops)
    without = await calibrate(e, **groups)
    print("without thresholds: problems", without.problems)
    result = await calibrate(e, **groups, update_distance=0.25, merge_distance=0.5)
    print("expected: no problem with update_distance=0.25 (paraphrase 'should be: merge (or update)')")
    print("got:", result.problems, "|", result.report().splitlines()[-1])
    return int(bool(result.problems))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
