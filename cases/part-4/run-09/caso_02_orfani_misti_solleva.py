"""caso 02 — due file orfani con spec_key di tipo diverso: sorted() fuori dal try di _load,
Garrison() SOLLEVA e nessun presidio parte."""
import json, os, shutil, sys, tempfile, time, logging
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
logging.disable(logging.CRITICAL)
import circle_garrison as G
from types import SimpleNamespace as V
CAT = {"k1_tower": V(box="kingdom", trigger_source="pyramid", trigger_batch=1,
                     trigger_cooldown=900, trigger_max_wait=0)}
T0 = 1_800_000_000.0
tmp = tempfile.mkdtemp()
def put(name, doc):
    with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
        json.dump(doc, f)
def busta(tag, ts):
    return {"ts": ts, "source": "pyramid", "mittente": "outpost", "payload": {"r": tag}}
difetto = False
try:
    put("vecchio_a.json", {"version": 1, "spec_key": 7, "queue": []})
    put("vecchio_b.json", {"version": 1, "spec_key": "cerchio_tolto", "queue": []})
    print("atteso : Garrison() non solleva (un file malformato perde UN presidio, non tutti)")
    try:
        g = G.Garrison(catalogo=CAT, state_dir=tmp, orologio=lambda: T0)
        print(f"ottenuto: costruito, presidi={sorted(g.watches())}")
    except Exception as e:
        print(f"ottenuto: Garrison() ha sollevato {type(e).__name__}: {e}")
        difetto = True
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DIFETTO PRESENTE" if difetto else "difetto assente")
sys.exit(1 if difetto else 0)
