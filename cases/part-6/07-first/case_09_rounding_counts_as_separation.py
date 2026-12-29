"""Two pairs at the same distance (zero: identical vectors) are 'separated' by a float32 rounding error."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore, calibrate

NAMES = ["Alice", "Bruno", "Carla", "Diego", "Elena", "Fabio", "Greta", "Hugo", "Irene", "Marco"]
def swap(verb, a, b, more): return (f"{a} {verb} {b} {more}", f"{b} {verb} {a} {more}")   # two different facts
para = [("invoice payment client thirty day", "client invoice payment thirty day"),
        ("deploy frozen friday evening", "friday evening deploy frozen"),
        ("report metric unit", "metric unit report"), ("server backup monday night", "monday night server backup")]
unrel = [swap(v, a, b, m) for v in ("pays", "manages", "calls") for a in NAMES for b in NAMES if a < b
         for m in ("monthly", "every friday morning")]

async def main(tmp):
    e = HashingEmbedder()
    for p in para:
        for u in unrel:
            vp, vu = await e.embed(list(p), "document"), await e.embed(list(u), "document")
            if vp[0] != vp[1] or vu[0] != vu[1]:
                continue                       # only pairs whose two vectors are identical, number by number
            r = await calibrate(e, paraphrases=[p], unrelated=[u])
            if r.discriminates and not r.problems:
                print("paraphrase", p, "- its two vectors are identical")
                print("unrelated ", u, "- its two vectors are identical")
                print("measured:", r.worst("paraphrases", max), "and", r.worst("unrelated", min))
                print("expected: verdict: do not trust these thresholds (exit code 1)")
                print("got     :", r.report().splitlines()[-1], "(exit code 0); suggested merge_distance",
                      r.suggested_merge)
                async with MemoryStore(os.path.join(tmp, "m.db"), e) as m:
                    await m.remember(u[0]); d = await m.remember(u[1])
                print("the store, with its default thresholds, takes the second fact for the first:", d.op, d.distance)
                return True
    print("no such pair passed")
    return False
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
