"""Garrison.forget() of an orphan whose file cannot be removed (a state folder that is read-only)
swallows the OSError, logs «scartate N buste orfane» and returns N: the caller is told the
envelopes are gone, and at the next start the same orphan is back with all of them."""
import json, logging, os, shutil, stat, sys, tempfile, types
sys.path.insert(0, os.getcwd())
import circle_garrison

if os.geteuid() == 0:
    print("cannot run as root (a read-only folder does not stop root)"); sys.exit(0)
tmp = tempfile.mkdtemp()
state = os.path.join(tmp, "state")
try:
    os.makedirs(state)
    with open(os.path.join(state, "old.json"), "w") as f:
        json.dump({"version": circle_garrison.STATE_VERSION, "spec_key": "old", "source": "pyramid",
                   "queue": [{"ts": 1.0, "payload": {"receipt": "a.json"}},
                             {"ts": 2.0, "payload": {"receipt": "b.json"}}]}, f)
    cat = {"w": types.SimpleNamespace(trigger_source="pyramid", trigger_batch=1, trigger_cooldown=60.0,
                                      trigger_max_wait=0.0, box="b")}
    g = circle_garrison.Garrison(catalogo=cat, state_dir=state)
    os.chmod(state, stat.S_IRUSR | stat.S_IXUSR)            # the file cannot be removed
    try:
        n = g.forget("old")
        again = circle_garrison.Garrison(catalogo=cat, state_dir=state).orphans()
    finally:
        os.chmod(state, stat.S_IRWXU)
    print("expected: forget() says it could not remove the file (raises, returns 0, or logs an error)")
    print(f"got: forget('old') returned {n}; orphans at the next start: "
          f"{ {k: len(v.get('queue', [])) for k, v in again.items()} }")
    defect = n == 2 and "old" in again
    print("DEFECT: forget() reported 2 envelopes thrown away, and they are back" if defect else "no defect")
    sys.exit(1 if defect else 0)
finally:
    os.chmod(state, stat.S_IRWXU) if os.path.isdir(state) else None
    shutil.rmtree(tmp, ignore_errors=True)
