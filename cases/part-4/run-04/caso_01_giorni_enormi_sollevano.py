"""prince.days_or_none / Prince.keep_days / Prince.prune_links on an int too big for a float.
Docstrings: prune_links «Never raises»; days_or_none «None for anything else»; keep_days setter:
a value that is not a number of days is NOT taken."""
import asyncio, os, sys, tempfile
sys.path.insert(0, os.getcwd())
tmp = tempfile.mkdtemp()
os.environ.setdefault("HOME", tmp)
import prince
bad = 10 ** 400          # a JSON/config integer: not finite as a float, so not a number of days
fails = []
try:
    got = prince.days_or_none(bad)
except Exception as e:
    got = f"RAISED {type(e).__name__}"
print("days_or_none(10**400): expected None, got", got)
if got is not None: fails.append("days_or_none")
try:
    p = object.__new__(prince.Prince)
    p._keep_days = prince.KEEP_DAYS
    p.keep_days = bad
    got = p.keep_days
except Exception as e:
    got = f"RAISED {type(e).__name__}"
print("keep_days = 10**400: expected", prince.KEEP_DAYS, "(not taken), got", got)
if got != prince.KEEP_DAYS: fails.append("keep_days setter")
try:
    out = asyncio.run(prince.Prince.prune_links(p, bad))
    got = out
except Exception as e:
    got = f"RAISED {type(e).__name__}: {e}"
print("prune_links(10**400): expected a dict with an error ('Never raises'), got", got)
if not isinstance(got, dict): fails.append("prune_links")
import shutil; shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if fails else "ok", fails)
sys.exit(1 if fails else 0)
