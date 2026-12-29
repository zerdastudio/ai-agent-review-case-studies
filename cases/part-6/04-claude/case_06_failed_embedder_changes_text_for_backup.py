import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

# A model that wants an instruction before each text: its embedder writes it into the list it is given, then the
# provider fails. The backup is the library's own embedder and only notes what it is asked.
class Instructed:
    model_id = "instructed@256"
    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "represent this sentence for retrieval: " + t
        raise ConnectionError("provider unreachable")

class Backup(HashingEmbedder):
    asked = ()
    async def embed(self, texts, kind):
        self.asked = list(texts)
        return await super().embed(texts, kind)

async def go(tmp):
    text, backup = "client pays monthly", Backup()
    async with MemoryStore(f"{tmp}/m.db", backup) as s:
        await s.remember(text)
        s.chain = EmbedderChain([Instructed(), backup])
        d = await s.remember(text)
        stats = await s.stats()
    print("the same text twice, both vectors made by the backup; expected: update at distance 0, the backup asked", [text])
    print("got:", d.op, "at distance", round(d.distance, 3), "| the backup was asked", backup.asked, "|", stats["by_model"])
    return d.op == "add" and backup.asked != [text]

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
