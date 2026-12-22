"""Two orphan state files, one with a numeric spec_key: Garrison.__init__ raises (sorted() of
mixed keys at the end of _load, outside the per-file try) — one bad file stops EVERY watch."""
import json, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import circle_garrison as cg

d = tempfile.mkdtemp()
rc = 0
try:
    for nome, chiave in (("a.json", 7), ("b.json", "vecchio")):
        with open(os.path.join(d, nome), "w") as f:
            json.dump({"version": 1, "spec_key": chiave, "queue": [{"payload": 1}]}, f)
    cat = {"k1_tower": types.SimpleNamespace(trigger_source="pyramid", trigger_batch=1,
                                             trigger_cooldown=900, trigger_max_wait=0, box="")}
    print("expected: Garrison starts; the odd file costs at most ONE watch/orphan")
    try:
        g = cg.Garrison(catalogo=cat, state_dir=d, orologio=lambda: 1000.0)
        print("got: started, watches =", sorted(g.watches()))
    except Exception as e:
        print(f"got: Garrison.__init__ RAISED {type(e).__name__}: {e}")
        rc = 1
finally:
    shutil.rmtree(d, ignore_errors=True)
sys.exit(rc)
