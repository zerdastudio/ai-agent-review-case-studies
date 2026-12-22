"""caso_01: days_or_none / Prince.prune_links / keep_days raise OverflowError on a huge integer.

prince.days_or_none promises None "for anything else"; Prince.prune_links says "Never raises".
float(10**400) raises OverflowError, which days_or_none does not catch.
"""
import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.getcwd())
tmp = tempfile.mkdtemp(prefix="caso01_")
logging.disable(logging.CRITICAL)
bad = 0
try:
    os.environ.setdefault("HOME", tmp)
    import prince

    huge = 10 ** 400
    # 1) days_or_none
    try:
        got = prince.days_or_none(huge)
        print(f"days_or_none(10**400): expected None, got {got!r}")
    except Exception as e:
        print(f"days_or_none(10**400): expected None, got RAISE {type(e).__name__}: {e}")
        bad = 1

    p = prince.Prince()
    # 2) prune_links: "Returns {...}. Never raises."
    try:
        out = asyncio.run(p.prune_links(huge))
        print(f"Prince.prune_links(10**400): expected a dict with an error, got {out!r}")
    except Exception as e:
        print(f"Prince.prune_links(10**400): expected a dict with an error (never raises), "
              f"got RAISE {type(e).__name__}: {e}")
        bad = 1
    # 3) keep_days setter: "a value that is not a number of days is NOT taken ... and it is said"
    before = p.keep_days
    try:
        p.keep_days = huge
        print(f"keep_days = 10**400: expected not taken, kept {before}; got {p.keep_days}")
    except Exception as e:
        print(f"keep_days = 10**400: expected not taken (logged), got RAISE {type(e).__name__}: {e}")
        bad = 1
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT PRESENT" if bad else "no defect")
sys.exit(bad)
