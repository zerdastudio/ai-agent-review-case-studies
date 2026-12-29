"""An embedder that edits the list it is given (an E5-style prefix, in place) and then fails: the fallback embeds the
edited text, and its vector is stored next to a text it does not describe."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

FACT = "Deploys are frozen on Fridays."


class Prefixing:
    model_id = "e5@native"
    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = "passage: " + t       # what its model wants
        raise ConnectionError("provider down")


class Backup(HashingEmbedder):
    seen = ()
    async def embed(self, texts, kind):
        self.seen = list(texts)
        return await super().embed(texts, kind)


async def go(tmp):
    backup = Backup()
    async with MemoryStore(os.path.join(tmp, "m.db"), EmbedderChain([Prefixing(), backup])) as s:
        await s.remember(FACT)
        seen = backup.seen
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder()) as s:   # same space, the backup alone
        [hit] = await s.recall(FACT)
        again = await s.remember(FACT)
    return seen, hit, again

tmp = tempfile.mkdtemp()
try:
    seen, hit, again = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp)
print(f"text to embed: expected the backup to get {[FACT]}, got {seen}")
print(f"stored text {hit.text!r}: expected its own vector (distance 0.000), got distance {hit.distance:.3f}")
print(f"the same text again: expected update, got {again.op}")
sys.exit(1 if seen != [FACT] or hit.distance > 1e-5 else 0)
