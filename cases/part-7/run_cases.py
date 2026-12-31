"""Run the 398 cases of part 6 on one version of zerda-vector-memory, and compare each exit with part 7's table.

Usage:  python3 run_cases.py <folder> 2.0.4 | 2.0.5 | 2.0.6

<folder> is what `pip install --target <folder> --no-deps zerda-vector-memory==2.0.6` leaves, or a clone of
zerdastudio/vector-memory. The cases are those of ../part-6, unchanged, and they run in the same way: this script uses
the function of that folder's run_cases.py. Then it runs the two cases of `adapted/`: on 2.0.5 and 2.0.6 their
originals end with an error of their own, because they read a line of output that is no longer printed. Only that
read was changed.

The Python that runs this script must have numpy. Not as root. Exits 0 only if every exit is the expected one.
"""
import csv
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "part-6"))
import run_cases as part6  # noqa: E402

TABLE = os.path.join(HERE, "..", "..", "data", "part-7", "cases.tsv")
VERSIONS = ("2.0.4", "2.0.5", "2.0.6")


def main():
    folder = os.path.abspath(sys.argv[1]) if len(sys.argv) == 3 else ""
    package = next((p for p in (os.path.join(folder, "vector_memory"), os.path.join(folder, "src", "vector_memory"))
                    if folder and os.path.isdir(p)), None)
    if package is None or sys.argv[2] not in VERSIONS:
        sys.exit("usage: python3 run_cases.py <folder with the library> 2.0.4 | 2.0.5 | 2.0.6")
    try:
        import numpy  # noqa: F401
    except ImportError:
        sys.exit("this Python has no numpy: the library needs it")
    version = sys.argv[2]
    with open(TABLE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    expected = {(r["run"], r["file"]): r["exit_" + version.replace(".", "_")] for r in rows}
    adapted = {(os.path.join("..", "part-7", "adapted"), name): "1" if version == "2.0.4" else "0"
               for name in sorted(os.listdir(os.path.join(HERE, "adapted")))}
    every = {**expected, **adapted}
    with ThreadPoolExecutor(4) as pool:
        exits = dict(zip(every, pool.map(lambda c: part6.run_one(package, *c), every)))
    wrong = [c for c in every if exits[c] != every[c]]
    for c in wrong:
        print(f"{c[0]}/{c[1]}: exit {exits[c]}, expected {every[c]}")
    said = [exits[c] for c in expected]
    print(f"{len(expected)} cases: " + ", ".join(f"exit {c}: {said.count(c)}" for c in sorted(set(said))))
    print(f"{len(adapted)} adapted cases: exits " + ", ".join(exits[c] for c in adapted))
    print(f"not as expected: {len(wrong)}")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
