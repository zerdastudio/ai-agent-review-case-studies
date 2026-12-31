"""calibrate refuses a threshold and prints an interval that contains it."""
import asyncio, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory.calibrate import calibrate


class Table:
    model_id = "table@2"
    distance = {"base": 0.0, "paraphrase": 0.2, "other fact": 0.2996}

    async def embed(self, texts, kind):
        cosines = [1 - self.distance[t] for t in texts]
        return [[c, (1 - c * c) ** 0.5] for c in cosines]

result = asyncio.run(calibrate(Table(), paraphrases=[("base", "paraphrase")], unrelated=[("base", "other fact")],
                               merge_distance=0.3))
print("measured, closest unrelated pair:", result.worst("unrelated", min))
print("expected: no problem, or an interval that leaves 0.3 out")
print("got:     ", result.problems)
bad = False
for p in result.problems:
    m = re.search(r"merge_distance (\S+) is outside \((\S+), (\S+)\]", p)
    if m and float(m[2]) < float(m[1]) <= float(m[3]):
        bad = True
        print(f"{m[1]} is inside ({m[2]}, {m[3]}]: the sentence is false")
sys.exit(1 if bad else 0)
