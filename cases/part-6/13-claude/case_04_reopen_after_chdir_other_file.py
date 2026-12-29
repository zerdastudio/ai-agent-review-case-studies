"""A store with a relative path, closed and used again from another working directory, is not opened again: a new
empty file is made, and the memories are gone from every answer."""
import asyncio, logging, os, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


async def main(folder):
    (folder / "work").mkdir()
    os.chdir(folder)
    store = MemoryStore("memory.db", HashingEmbedder(64))
    await store.remember("the client pays invoices monthly")
    os.chdir("work")
    print("cwd changed, store open:   ", (await store.stats())["active"], "active")
    await store.close()
    stats, hits = await store.stats(), await store.recall("client invoices")     # "opens it again"
    op = (await store.remember("the client pays invoices monthly")).op
    await store.close()
    print("expected after the close:   1 active, 1 hit, the same fact again -> update")
    print(f"got:                        {stats['active']} active, {len(hits)} hits, the same fact again -> {op}")
    print("files:", sorted(str(p.relative_to(folder)) for p in folder.rglob("*.db")))
    return stats["active"] != 1 or not hits or op != "update"

folder, home = Path(tempfile.mkdtemp()), os.getcwd()
try:
    bad = asyncio.run(main(folder))
finally:
    os.chdir(home)
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(bad)
