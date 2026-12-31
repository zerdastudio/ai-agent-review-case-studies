"""calibrate refuses merge_distance 0.5 because it is "outside (0.200, 0.500]": an interval that contains it."""
import asyncio
import math
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import calibrate  # noqa: E402

# distance of each text from "base"
AT = {"base": 0.0, "typo": 0.05, "paraphrase": 0.2, "other fact": 0.4997}


class Plane:
    """Unit vectors in a plane, each at a chosen cosine distance from "base"."""
    model_id = "plane@2"

    async def embed(self, texts, kind):
        return [[1 - AT[t], math.sqrt(1 - (1 - AT[t]) ** 2)] for t in texts]


def main():
    c = asyncio.run(calibrate(Plane(), duplicates=[("base", "typo")], paraphrases=[("base", "paraphrase")],
                              unrelated=[("base", "other fact")], merge_distance=0.5))
    print("measured: closest unrelated pair at", c.distances["unrelated"][0][2])
    print("\n".join(line for line in c.report().splitlines() if line.startswith(("PROBLEM", "verdict"))))
    bad = []
    for p in c.problems:
        m = re.search(r"merge_distance (\S+) is outside \((\S+), (\S+)\]", p)
        if m:
            value, low, high = map(float, m.groups())
            if low < value <= high:
                bad.append(f"{value} is inside ({m[2]}, {m[3]}]")
    print("expected: an interval that leaves out the refused value 0.5")
    print("got:     ", "; ".join(bad) or "as expected")
    return 1 if bad else 0


folder = tempfile.mkdtemp()
try:
    code = main()
finally:
    shutil.rmtree(folder)
sys.exit(code)
