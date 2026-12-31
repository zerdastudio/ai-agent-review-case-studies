"""The chain gives every embedder the same list: what a failed one wrote in it is what the fallback embeds."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)
TEXT = "red car"


class PrefixingPrimary:
    """Adds the prefix its model wants (as E5 models do) in the list it was given, then its provider is down."""
    model_id = "primary@256"

    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "passage: " + t
        raise ConnectionError("provider down")


class Backup(HashingEmbedder):
    seen = []

    async def embed(self, texts, kind):
        self.seen.append(list(texts))
        return await super().embed(texts, kind)


async def main(folder):
    path = os.path.join(folder, "m.db")
    backup = Backup()
    async with MemoryStore(path, EmbedderChain([PrefixingPrimary(), backup])) as store:
        first = await store.remember(TEXT)
    print(f"stored text: {first.text!r}, stamp {first.model_id}; text the backup embedded: {backup.seen[0][0]!r}")
    async with MemoryStore(path, HashingEmbedder()) as store:      # same file, same space, the backup alone
        again = await store.remember(TEXT)
        active = (await store.stats())["active"]
    print("expected: the backup embeds 'red car'; the same text again is an update at distance 0, 1 memory")
    print(f"got:      {again.op} at distance {again.distance:.3f}, {active} memories")
    return backup.seen[0] != [TEXT] and again.op != "update"


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
