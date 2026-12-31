"""recall throws its answer away when it cannot write the use counter."""
import asyncio, os, shutil, sqlite3, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.dont_write_bytecode = True

from vector_memory import MemoryStore

def finish(tmp, expected, got, defect):
    shutil.rmtree(tmp, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "ok")
    sys.exit(1 if defect else 0)


class Table:
    """A small offline embedder: text -> vector. Fails when `up` is False."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id, self.up = table, model_id, True
    async def embed(self, texts, kind):
        if not self.up:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


class During:
    """A reranker during whose work something else happens in the store."""
    def __init__(self, action):
        self.action = action
    async def rerank(self, query, documents):
        await self.action()
        return [1.0] * len(documents)


async def go(tmp):
    path = os.path.join(tmp, "m.db")
    async with MemoryStore(path, Table({"fact": [1., 0.]})) as s:
        await s.remember("fact")
        other = sqlite3.connect(path)
        other.execute("BEGIN IMMEDIATE")     # another program is writing: readers are still allowed
        try:
            print("get, meanwhile:", await s.get(1))
            return [h.text for h in await s.recall("fact")]
        except Exception as e:
            return e
        finally:
            other.rollback(); other.close()

tmp = tempfile.mkdtemp()
got = asyncio.run(go(tmp))
finish(tmp, "['fact'] (or ValueError / EmbeddingError)", repr(got), isinstance(got, sqlite3.Error))
