"""One state file with a valid version and a spec_key that is not a string makes Garrison.__init__ RAISE
(sorted() over mixed orphan keys, outside the per-file try of _load): ALL watches are lost, not one."""
import sys, os, json, tempfile, shutil, logging
sys.path.insert(0, os.getcwd()); sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from types import SimpleNamespace as NS
import circle_garrison as cg

root = tempfile.mkdtemp()
bad = 0
try:
    d = os.path.join(root, "state"); os.makedirs(d)
    def put(name, key):
        with open(os.path.join(d, name), "w") as f:
            json.dump({"version": cg.STATE_VERSION, "spec_key": key, "source": "pyramid", "ts": 1.0,
                       "queue": [], "last_opened": None, "first_ts": None, "discarded": 0}, f)
    put("old_circle.json", "old_circle")      # an orphan: circle no longer watched
    put("weird.json", 5)                       # a corrupted/merged file: valid JSON, right version
    cat = {"k1_tower": NS(trigger_source="pyramid", trigger_batch=1, trigger_cooldown=900.0,
                          trigger_max_wait=0.0, box="")}
    print("expected: the Garrison starts, 'k1_tower' watched; at worst the odd file is skipped/blocked "
          "(\"un file corrotto perde UN presidio, non tutti\")")
    try:
        g = cg.Garrison(catalogo=cat, state_dir=d)
        print("got: Garrison started, watches =", sorted(g.watches()))
    except Exception as e:
        print(f"got: Garrison.__init__ raised {type(e).__name__}: {e}")
        bad = 1
finally:
    shutil.rmtree(root, ignore_errors=True)
print("DEFECT PRESENT" if bad else "ok")
sys.exit(bad)
