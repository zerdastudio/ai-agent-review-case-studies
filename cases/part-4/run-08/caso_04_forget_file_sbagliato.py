"""Caso 04: forget() di un orfano il cui file non si chiama come la sua chiave (qui: spec_key vuoto,
file 'resto.json') cancella _path(chiave) invece del file vero: dice di aver buttato le buste,
ma il file resta e all'avvio dopo l'orfano torna."""
import json, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
logging.disable(logging.CRITICAL)
import circle_garrison

tmp = tempfile.mkdtemp()
try:
    doc = {"version": circle_garrison.STATE_VERSION, "spec_key": "", "source": "pyramid",
           "queue": [{"ts": 1.0, "payload": {"receipt": "r"}}], "last_opened": None, "discarded": 0}
    with open(os.path.join(tmp, "resto.json"), "w") as f:
        json.dump(doc, f)
    g = circle_garrison.Garrison(catalogo={}, state_dir=tmp)
    chiavi = list(g.orphans())
    n = g.forget(chiavi[0])
    g2 = circle_garrison.Garrison(catalogo={}, state_dir=tmp)
    print(f"orfani={chiavi}; forget ha detto {n} buste buttate")
    print(f"atteso: file tolto, nessun orfano al riavvio")
    print(f"ottenuto: file c'e'={os.path.exists(os.path.join(tmp, 'resto.json'))} orfani al riavvio={list(g2.orphans())}")
    difetto = bool(g2.orphans())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DIFETTO" if difetto else "ok")
sys.exit(1 if difetto else 0)
