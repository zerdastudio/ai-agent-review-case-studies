"""forget() of an orphan whose `queue` is a number: raises TypeError AFTER taking the orphan out
of memory and BEFORE removing its file — the orphan is gone from orphans() and is back at the
next start."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import circle_garrison as cg

d = tempfile.mkdtemp()
rc = 0
try:
    fp = os.path.join(d, "vecchio.json")
    with open(fp, "w") as f:
        json.dump({"version": 1, "spec_key": "vecchio", "queue": 5}, f)
    g = cg.Garrison(catalogo={}, state_dir=d, orologio=lambda: 1000.0)
    print("orphans at start:", sorted(g.orphans()), "| queued():", g.queued())
    print("expected: forget('vecchio') returns a count and removes vecchio.json")
    try:
        n = g.forget("vecchio")
        print(f"got: returned {n}, file still there = {os.path.exists(fp)}")
        rc = 1 if os.path.exists(fp) else 0
    except Exception as e:
        print(f"got: RAISED {type(e).__name__}: {e}; orphans() now = {sorted(g.orphans())}, "
              f"file still there = {os.path.exists(fp)}")
        rc = 1
finally:
    shutil.rmtree(d, ignore_errors=True)
sys.exit(rc)
