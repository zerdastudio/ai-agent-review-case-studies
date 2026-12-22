"""D1 says a `first_ts` that is there and is not a finite number stops the watch, "in both branches,
the other-source one too". The other-source branch of Garrison._load reads only last_opened."""
import sys, os, json, tempfile, shutil, logging
sys.path.insert(0, os.getcwd())
logging.disable(logging.CRITICAL)
import circle_garrison as G

class V:
    box = "kingdom"; trigger_source = "pyramid"; trigger_batch = 1; trigger_cooldown = 300.0
    def __init__(s, **k): s.__dict__.update(k)

tmp = tempfile.mkdtemp()
try:
    sd = os.path.join(tmp, "st"); os.makedirs(sd)
    doc = {"version": G.STATE_VERSION, "spec_key": "k1_tower", "source": "outpost",
           "ts": 1.0, "queue": [], "last_opened": 5.0, "first_ts": "garbage", "discarded": 0}
    json.dump(doc, open(os.path.join(sd, "k1_tower.json"), "w"))
    g = G.Garrison(catalogo={"k1_tower": V()}, state_dir=sd, orologio=lambda: 1000.0)
    nl = g.not_loaded("k1_tower")
    print("expected: watch stays still (not_loaded set, room()==0) because first_ts is not a number")
    print(f"got: not_loaded={nl!r} room={g.room('k1_tower')} loaded_whole={g.loaded_whole}")
    bad = (nl == "")
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
