import asyncio, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as NS
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Prefixing(HashingEmbedder):
    """A primary that puts its model's prefix on the texts, in the list it was given; its provider may be down."""
    down = True

    async def embed(self, texts, kind):
        for i, t in enumerate(texts):
            texts[i] = f"passage: represent this {kind}: {t}"
        if self.down:
            raise ConnectionError("provider unreachable")
        return await super().embed(texts, kind)


async def main(db):
    text = "invoices monthly"
    backup = HashingEmbedder(name="backup")
    # 1. the primary fails, the backup answers
    async with MemoryStore(db, EmbedderChain([Prefixing(name="primary"), backup])) as s:
        await s.remember(text)
    async with MemoryStore(db, backup) as s:       # the backup alone, asked about the very same text
        again = await s.remember(text)
        stats = await s.stats()
    print("expected: the backup's vector is the one of the stored text: op=update, distance 0.000, 1 active memory")
    print(f"got: op={again.op}, distance {again.distance:.3f}, {stats['active']} active memories")
    # 2. the primary answers, and calibrate looks for the texts it asked about
    works = Prefixing(name="primary")
    works.down = False
    try:
        await calibrate(works, paraphrases=[("red car", "red cars")], unrelated=[("red car", "blue sky")])
        broken = False
        print("calibrate: measured")
    except KeyError as e:
        broken = True
        print(f"calibrate: expected a measure, got KeyError({e})")
    return again.op != "update" or stats["active"] != 1 or broken


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
