"""Run the 205 cases of part 5 on a copy of a zerda-llm-router tree, and compare each exit with the table's.

Usage:  python3 run_cases.py <folder of a clone of zerdastudio/llm-router> [release | v2.1.0 | reviewed]

The second word names the column of data/part-5/cases.tsv the exits are compared with (default: release). A case exits
1 when the defect it proves is there and 0 when it is not. On the release the cases of the 24 cured defects are
expected to exit 0, and those of the 13 defects left open to exit 1. A case that ends with a traceback says nothing about
its defect, and is shown as `error`: on v2.1.0, some cases use what only 2.1.1 has.

The tree's src/ is copied to a temporary folder for each run, with the run's cases in a `review/` folder next to it, and
each case runs from there as the runs were asked to run it: `python3 -B review/<case>`, no network needed, at most 60
seconds. Nothing is written in the clone. Standard library only. Exits 0 only if every exit is the expected one.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "..", "..", "data", "part-5", "cases.tsv")


def run_all(tree, cases, python=sys.executable):
    """How each case ends, in the order of `cases` [(run, file)]: 0, 1, error (a traceback: no verdict) or timeout."""
    work = tempfile.mkdtemp(prefix="part5_cases_")
    try:
        for run in {run for run, _ in cases}:
            shutil.copytree(os.path.join(tree, "src"), os.path.join(work, run, "src"))
            shutil.copytree(os.path.join(HERE, f"run-{int(run):02d}"), os.path.join(work, run, "review"))

        def one(case):
            run, name = case
            try:
                r = subprocess.run([python, "-B", os.path.join("review", name)], cwd=os.path.join(work, run),
                                   capture_output=True, text=True, timeout=60)
            except subprocess.TimeoutExpired:
                return "timeout"
            crashed = r.returncode != 0 and "Traceback (most recent call last)" in r.stderr
            return "error" if crashed else str(r.returncode)

        with ThreadPoolExecutor(4) as pool:
            return list(pool.map(one, cases))
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    column = {"release": "exit_release", "v2.1.0": "exit_2_1_0", "reviewed": "exit_reviewed"}.get(
        sys.argv[2] if len(sys.argv) == 3 else "release")
    if len(sys.argv) not in (2, 3) or column is None or not os.path.isdir(os.path.join(sys.argv[1], "src", "llm_router")):
        sys.exit("usage: python3 run_cases.py <folder of a clone of llm-router> [release | v2.1.0 | reviewed]")
    with open(TABLE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    exits = run_all(os.path.abspath(sys.argv[1]), [(r["run"], r["file"]) for r in rows])
    wrong = 0
    for r, code in zip(rows, exits):
        if code != r[column]:
            wrong += 1
            print(f"run {r['run']:>2}  {r['defect']:13s} {r['file']}: exit {code}, expected {r[column]}")
    print(f"{len(rows)} cases: " + ", ".join(f"exit {c}: {exits.count(c)}" for c in sorted(set(exits)))
          + f"; not as expected: {wrong}")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
