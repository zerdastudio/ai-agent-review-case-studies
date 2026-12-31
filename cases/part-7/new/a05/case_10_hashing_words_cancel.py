"""HashingEmbedder: two different words in one bucket with opposite signs erase each other."""
import asyncio, itertools, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
WORDS = """client invoice payment report metric unit deploy friday staging database reset monday night server backup
model memory agent user task budget email phone office meeting project manager team holiday contract price order
delivery customer support ticket password account bank tax salary train flight hotel paris london berlin rome milan
coffee tea lunch dinner garden house car bike road river music film book paper pencil window door table chair""".split()


async def main(folder):
    emb = HashingEmbedder()          # the default 256 numbers
    one = dict(zip(WORDS, await emb.embed(WORDS, "document")))
    pairs = [(a, b) for a, b in itertools.combinations(WORDS, 2)
             if sum(x * y for x, y in zip(one[a], one[b])) < -0.99]
    print("pairs of everyday words that erase each other:", pairs)
    if not pairs:
        return False
    a, b = pairs[0]
    c, d = [w for w in WORDS if abs(sum(x * y for x, y in zip(one[w], one[a]))) < 0.01][:2]
    t1, t2 = f"{a} {b} {c}", f"{a} {b} {d}"
    async with MemoryStore(os.path.join(folder, "m.db"), emb) as store:
        await store.remember(t1)
        dist = (await store.recall(t2))[0].distance
        print(f"{t1!r} ~ {t2!r}: two words of three shared")
        print("expected: close (about 0.33)")
        print(f"got:      distance {dist:.3f}, as far as texts with no word in common")
        try:
            print(f"remember({a + ' ' + b!r}):", (await store.remember(f"{a} {b}")).op)
            refused = False
        except EmbeddingError as e:
            print(f"remember({a + ' ' + b!r}): EmbeddingError: {e}")
            refused = True
    return dist > 0.99 or refused

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
