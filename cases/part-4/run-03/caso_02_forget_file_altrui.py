"""caso_02: Garrison.forget(key) unlinks the file named after the key, not the file the orphan was read from.

State folder, no watches: 'a.json' carries spec_key 'b'; 'b.json' carries spec_key 'c'.
Both are orphans (b from a.json, c from b.json). forget('b') must throw away the envelopes of 'b'
only; it deletes b.json instead — the queue of orphan 'c' — and leaves a.json, so 'b' comes back.
"""
import json, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.getcwd())
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp(prefix="caso02_")
bad = 0
try:
    import circle_garrison as G
    st = os.path.join(tmp, "state")
    os.makedirs(st)
    def put(name, key, n):
        with open(os.path.join(st, name), "w", encoding="utf-8") as f:
            json.dump({"version": G.STATE_VERSION, "spec_key": key, "source": "pyramid",
                       "queue": [{"id": f"{key}-{i}", "ts": 1.0} for i in range(n)]}, f)
    put("a.json", "b", 2)
    put("b.json", "c", 3)

    g = G.Garrison(catalogo={}, state_dir=st)
    print("orphans at start:", sorted(g.orphans()), "loaded_whole:", g.loaded_whole)
    n = g.forget("b")
    print("forget('b') returned", n)
    left = sorted(os.listdir(st))
    print("files left: expected ['b.json'] (c's queue kept, b's file gone); got", left)
    g2 = G.Garrison(catalogo={}, state_dir=st)
    o2 = sorted(g2.orphans())
    print("orphans after restart: expected ['c']; got", o2)
    if "c" not in o2 or "b" in o2:
        bad = 1
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT PRESENT" if bad else "no defect")
sys.exit(bad)
