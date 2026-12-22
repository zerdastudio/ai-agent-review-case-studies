"""Garrison.forget() unlinks self._path(spec_key), not the file the orphan was read from.
_load files an orphan under `chiave or nome` and accepts any file name for it (orfani_file), so the
two can differ. Docstring: «Butta le buste orfane di un cerchio, deliberatamente»."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
import circle_garrison as g
tmp = tempfile.mkdtemp()
try:
    d = os.path.join(tmp, "state"); os.makedirs(d)
    env = [{"ts": 1.0, "source": "s", "mittente": "", "payload": {"x": 1}}]
    def w(name, key):
        doc = {"version": g.STATE_VERSION, "queue": env, "last_opened": None, "first_ts": 1.0, "discarded": 0}
        if key is not None: doc["spec_key"] = key
        json.dump(doc, open(os.path.join(d, name), "w"))
    w("alfa.json", "beta")        # orphan «beta», in a file that is not beta.json
    w("beta.json", "gamma")       # orphan «gamma», in beta.json
    w("senza_chiave.json", None)  # orphan with no key: named after its file
    gar = g.Garrison(catalogo={}, state_dir=d, orologio=lambda: 100.0)
    print("orphans:", sorted(gar.orphans()))
    fails = []
    n = gar.forget("beta")
    print("forget('beta') ->", n, "; files now:", sorted(os.listdir(d)))
    # expected: alfa.json (beta's file) gone, beta.json (gamma's, not forgotten) kept
    if not os.path.exists(os.path.join(d, "beta.json")):
        fails.append("forget('beta') removed beta.json, the file of orphan 'gamma'")
    if os.path.exists(os.path.join(d, "alfa.json")):
        fails.append("forget('beta') left alfa.json, the file it was read from")
    k = [x for x in gar.orphans() if x.startswith("senza")]
    if k:
        gar.forget(k[0])
        print("forget(%r) -> files now: %s" % (k[0], sorted(os.listdir(d))))
        if os.path.exists(os.path.join(d, "senza_chiave.json")):
            fails.append("forget of a keyless orphan left its file: it comes back at the next start")
    print("expected: only the forgotten orphan's file goes; got problems:", fails)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if fails else "ok")
sys.exit(1 if fails else 0)
