import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

from vector_memory import calibrate

T = {"0": 0.0, "dup": 0.2, "para near": 0.1, "para far": 0.3, "other": 0.8}


class Fixed:
    model_id = "t@2"

    async def embed(self, texts, kind):
        return [[1 - T[t], (1 - (1 - T[t]) ** 2) ** 0.5] for t in texts]


async def go():
    groups = dict(duplicates=[("0", "dup")], paraphrases=[("0", "para near"), ("0", "para far")],
                  unrelated=[("0", "other")])
    base = await calibrate(Fixed(), **groups)
    print("distances: duplicate 0.2, paraphrases 0.1 and 0.3, unrelated 0.8")
    print("without thresholds, problems:", base.problems)
    accepted = []
    for i in range(1, 200):
        r = await calibrate(Fixed(), **groups, update_distance=i / 100)
        if not r.problems:
            accepted.append(i / 100)
    r = await calibrate(Fixed(), **groups, update_distance=0.25, merge_distance=0.5)
    print("expected: update_distance=0.25, merge_distance=0.5 accepted (duplicate updated, paraphrases updated or "
          "merged, unrelated added)")
    print("got:     ", r.problems, "|", r.report().splitlines()[-1])
    print("update_distance values accepted between 0.01 and 1.99:", accepted)
    return 1 if not base.problems and r.problems and not accepted else 0

sys.exit(asyncio.run(go()))
