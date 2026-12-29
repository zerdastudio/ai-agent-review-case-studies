"""HashingEmbedder: two words that fall on the same number with opposite signs erase each other from the vector."""
import asyncio, logging, shutil, sys, tempfile
from itertools import combinations
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

WORDS = """client server invoice payment report meeting budget deadline project contract backup database friday monday
office london paris berlin coffee train flight hotel doctor garden kitchen window metric unit editor python release
deploy staging password account manager team salary holiday weekend morning evening birthday sister brother school
teacher music guitar piano football tennis running swimming cooking reading travel camera phone laptop printer paper
bridge river mountain forest island winter summer spring autumn water bread cheese apple orange lemon pepper sugar""".split()


async def main(folder):
    toy = HashingEmbedder()   # its default size
    one = {w: v for w, v in zip(WORDS, await toy.embed(WORDS, "document"))}
    where = {w: next((i, x) for i, x in enumerate(v) if x) for w, v in one.items()}
    a, b = next((a, b) for a, b in combinations(WORDS, 2)
                if where[a][0] == where[b][0] and where[a][1] == -where[b][1])
    free = [w for w in WORDS if where[w][0] != where[a][0]]
    x = free[0]
    y = next(w for w in free if where[w][0] != where[x][0])
    c, d = [w for w in free if where[w][0] not in (where[x][0], where[y][0])][:2]
    bad = False
    for name, p, q in (("control", c, d), ("case   ", a, b)):
        async with MemoryStore(str(folder / f"{name.strip()}.db"), toy) as store:
            await store.remember(f"{p} {q} {x}")
            got = await store.remember(f"{p} {q} {y}")
            print(f"{name}: '{p} {q} {x}' ~ '{p} {q} {y}' (2 words of 3 shared): distance {got.distance:.3f}")
            if name.strip() == "case":
                bad = got.distance > 0.9
        async with MemoryStore(str(folder / f"{name.strip()}2.db"), toy) as store:
            await store.remember(x)
            got = await store.remember(f"{p} {q} {x}")
            print(f"{name}: '{x}' then '{p} {q} {x}': {got.op}, distance {got.distance:.3f}, "
                  f"stored {(await store.stats())['active']}")
            if name.strip() == "case":
                bad = bad and got.op == "update"
    print("expected: the case like the control: close when words are shared, and the longer fact added")
    return bad

folder = Path(tempfile.mkdtemp())
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
