"""Run the 398 cases of part 6 on a copy of zerda-vector-memory, and compare each exit with the table's.

Usage:  python3 run_cases.py <folder> [2.0.4 | 2.0.5]

<folder> is what `pip install --target <folder> --no-deps zerda-vector-memory==2.0.4` leaves, or a clone of
zerdastudio/vector-memory. The second word names the column of data/part-6/cases.tsv the exits are compared with
(default: 2.0.4). A case exits 1 when what it shows is there and 0 when it is not. A case that ends with a traceback
of its own gives no verdict, and is shown as `error`.

The Python that runs this script must have numpy, the one dependency of the library. The package is copied to a
temporary folder for each case, under src/, with the case in a `review/` folder next to it, and the case runs from
there as the reviewers were asked to run it: `python3 -B review/<case>`, at most 60 seconds, with a home and a
temporary folder of its own. No case needs the network. Nothing is written in <folder>. Exits 0 only if every exit is
the expected one.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "..", "..", "data", "part-6", "cases.tsv")


def run_one(package, run, name):
    """How a case ends: 0, 1, error (a traceback: no verdict) or timeout."""
    work = tempfile.mkdtemp(prefix="part6_case_")
    try:
        shutil.copytree(package, os.path.join(work, "src", "vector_memory"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(work, "review"))
        os.makedirs(os.path.join(work, "tmp"))
        shutil.copy(os.path.join(HERE, run, name), os.path.join(work, "review", name))
        env = dict(os.environ, HOME=work, TMPDIR=os.path.join(work, "tmp"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("PYTHONPATH", None)
        try:
            r = subprocess.run([sys.executable, "-B", os.path.join("review", name)], cwd=work, env=env,
                               capture_output=True, text=True, errors="replace", timeout=60)
        except subprocess.TimeoutExpired:
            return "timeout"
        crashed = r.returncode != 0 and "Traceback (most recent call last)" in r.stderr
        return "error" if crashed else str(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    version = sys.argv[2] if len(sys.argv) == 3 else "2.0.4"
    folder = os.path.abspath(sys.argv[1]) if len(sys.argv) in (2, 3) else ""
    package = next((p for p in (os.path.join(folder, "vector_memory"), os.path.join(folder, "src", "vector_memory"))
                    if folder and os.path.isdir(p)), None)
    if package is None or version not in ("2.0.4", "2.0.5"):
        sys.exit("usage: python3 run_cases.py <folder with the library> [2.0.4 | 2.0.5]")
    try:
        import numpy  # noqa: F401
    except ImportError:
        sys.exit("this Python has no numpy: the library needs it")
    column = "exit_" + version.replace(".", "_")
    with open(TABLE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    expected = {(r["run"], r["file"]): r[column] for r in rows}      # three cases show two defects, and have two rows
    defects = {}
    for r in rows:
        defects.setdefault((r["run"], r["file"]), []).append(r["defect"])
    with ThreadPoolExecutor(4) as pool:
        exits = dict(zip(expected, pool.map(lambda c: run_one(package, *c), expected)))
    wrong = [c for c in expected if exits[c] != expected[c]]
    for c in wrong:
        print(f"{c[0]}/{c[1]} ({', '.join(defects[c])}): exit {exits[c]}, expected {expected[c]}")
    said = list(exits.values())
    print(f"{len(expected)} cases: " + ", ".join(f"exit {c}: {said.count(c)}" for c in sorted(set(said)))
          + f"; not as expected: {len(wrong)}")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
