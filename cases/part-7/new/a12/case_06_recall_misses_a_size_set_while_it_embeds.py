import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
from vector_memory import (Calibration, EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore, calibrate)
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: a fixed vector for each text."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(db):
    """Primary and backup share a stamp and differ in size. A memory written while the query is being embedded
    gives the stamp its size: the primary's answer has to be refused and the backup asked."""
    class Primary(Table):
        up, gate = False, None

        async def embed(self, texts, kind):
            if kind == "query" and self.gate is not None:
                entered.set()
                await self.gate.wait()
            elif not self.up:
                raise ConnectionError("down")
            return [[1.0, 0.0, 0.0] for _ in texts]
    entered = asyncio.Event()
    primary, backup = Primary({}, "m@native"), Table({"fact": [1.0, 0.0], "query": [1.0, 0.0]}, "m@native")
    async with MemoryStore(db, EmbedderChain([primary, backup])) as s:
        primary.gate = asyncio.Event()
        asking = asyncio.create_task(s.recall("query"))
        await entered.wait()
        await s.remember("fact")                  # by the backup: the stamp now has size 2
        primary.gate.set()
        got = [h.text for h in await asking]
        again = [h.text for h in await s.recall("query")]
    print("expected: ['fact'] (the size 3 is refused, the backup answers), as the same question gives now:", again)
    print("got:     ", got)
    return got != again


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
