"""Run the 217 cases of the thirty new reviews on one version of zerda-vector-memory, and compare each exit with the table.

Usage:  python3 run_new_cases.py <folder> 2.0.4 | 2.0.6

<folder> is what `pip install --target <folder> --no-deps zerda-vector-memory==2.0.6` leaves, or a clone of zerdastudio/vector-memory. The cases of
a01 to a15 were written on 2.0.4, those of b01 to b15 on 2.0.6; all of them run here on the version you name, as in part 6: each in a new folder of its own.

Two cases read `examples/pairs.toml` of the library, which the package does not carry: it is copied here, in examples/.
One case depends on timing: on 2.0.6 it exits 1 about three times in four. It runs up to twenty times, until it gives the exit of the
table.

The Python that runs this script must have numpy. Not as root. Exits 0 only if every exit is the expected one.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True

TABLE = os.path.join(HERE, "..", "..", "data", "part-7", "new_cases.tsv")
BY_TIMING = ("b03", "case_01_query_goes_to_old_size_during_reembed.py")


def run_one(package, case):
    """How a case ends: 0, 1, error (a traceback: no verdict) or timeout. As in part 6, with examples/ beside the code."""
    work = tempfile.mkdtemp(prefix="part7_case_")
    try:
        shutil.copytree(package, os.path.join(work, "src", "vector_memory"), ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(os.path.join(HERE, "examples"), os.path.join(work, "examples"))
        for name in ("review", "tmp"):
            os.makedirs(os.path.join(work, name))
        shutil.copy(os.path.join(HERE, "new", *case), os.path.join(work, "review", case[1]))
        env = dict(os.environ, HOME=work, TMPDIR=os.path.join(work, "tmp"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("PYTHONPATH", None)
        try:
            r = subprocess.run([sys.executable, "-B", os.path.join("review", case[1])], cwd=work, env=env,
                               capture_output=True, text=True, errors="replace", timeout=60)
        except subprocess.TimeoutExpired:
            return "timeout"
        crashed = r.returncode != 0 and "Traceback (most recent call last)" in r.stderr
        return "error" if crashed else str(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    folder = os.path.abspath(sys.argv[1]) if len(sys.argv) == 3 else ""
    package = next((p for p in (os.path.join(folder, "vector_memory"), os.path.join(folder, "src", "vector_memory"))
                    if folder and os.path.isdir(p)), None)
    if package is None or sys.argv[2] not in ("2.0.4", "2.0.6"):
        sys.exit("usage: python3 run_new_cases.py <folder with the library> 2.0.4 | 2.0.6")
    try:
        import numpy  # noqa: F401
    except ImportError:
        sys.exit("this Python has no numpy: the library needs it")
    column = "exit_" + sys.argv[2].replace(".", "_")
    with open(TABLE, encoding="utf-8", newline="") as f:
        expected = {(r["reading"], r["file"]): r[column] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}

    def run(case):
        return run_one(package, case)

    others = [c for c in expected if c != BY_TIMING]
    with ThreadPoolExecutor(4) as pool:
        exits = dict(zip(others, pool.map(run, others)))
    for _ in range(20):
        exits[BY_TIMING] = run(BY_TIMING)
        if exits[BY_TIMING] == expected[BY_TIMING]:
            break
    wrong = [c for c in expected if exits[c] != expected[c]]
    for c in wrong:
        print(f"{c[0]}/{c[1]}: exit {exits[c]}, expected {expected[c]}")
    for side, name in (("a", "written on 2.0.4"), ("b", "written on 2.0.6")):
        said = [exits[c] for c in expected if c[0][0] == side]
        print(f"{len(said)} cases {name}: " + ", ".join(f"exit {x}: {said.count(x)}" for x in sorted(set(said))))
    print(f"not as expected: {len(wrong)}")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
