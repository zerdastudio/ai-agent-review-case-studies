"""calibrate refuses an update threshold that treats every pair as the README table asks."""
import asyncio, os, shutil, sqlite3, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.dont_write_bytecode = True

from vector_memory.calibrate import calibrate
import math

def finish(tmp, expected, got, defect):
    shutil.rmtree(tmp, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "ok")
    sys.exit(1 if defect else 0)


class ByDistance:
    model_id = "t@many"
    def __init__(self, table): self.table = table
    async def embed(self, texts, kind): return [self.table[t] for t in texts]

table, groups = {}, {}
for g, ds in {"duplicates": [0.2], "paraphrases": [0.1, 0.3], "unrelated": [0.8]}.items():
    groups[g] = []
    for n, d in enumerate(ds):
        a, b = f"{g} {n} a", f"{g} {n} b"
        table[a], table[b] = [1.0, 0.0], [1 - d, math.sqrt(1 - (1 - d) ** 2)]
        groups[g].append((a, b))
tmp = tempfile.mkdtemp()
U, M = 0.25, 0.5
r = asyncio.run(calibrate(ByDistance(table), **groups, update_distance=U, merge_distance=M))
ops = {g: ["update" if d < U else "merge" if d < M else "add" for _, _, d in rows] for g, rows in r.distances.items()}
print("measured:", {g: [round(d, 3) for *_, d in rows] for g, rows in r.distances.items()})
print(f"what the store's rule does at update={U}, merge={M}:", ops)
fits = (set(ops["duplicates"]) == {"update"} and set(ops["paraphrases"]) <= {"update", "merge"}
        and set(ops["unrelated"]) == {"add"})
finish(tmp, f"every pair gets what the README table asks for: {fits}, so no problems", r.problems, fits and bool(r.problems))
