"""caso 05 — forget() di un orfano il cui file non si chiama come la sua chiave: dice di aver
buttato le buste, ma il file resta e al riavvio l orfano e di nuovo li."""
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
    put("stato_2025.json", {"version": 1, "spec_key": "cerchio_tolto", "source": "pyramid",
                            "queue": [busta("X", T0 - 99)], "last_opened": None})
    g = G.Garrison(catalogo=CAT, state_dir=tmp, orologio=lambda: T0)
    prima = sorted(g.orphans())
    n = g.forget("cerchio_tolto")
    g2 = G.Garrison(catalogo=CAT, state_dir=tmp, orologio=lambda: T0)
    print("atteso : forget() butta le buste orfane: dopo, il file non c'e e al riavvio orphans() e vuoto")
    print(f"ottenuto: orfani prima={prima} forget()->{n} file ancora sul disco={os.path.exists(os.path.join(tmp, 'stato_2025.json'))} "
          f"orfani al riavvio={sorted(g2.orphans())}")
    difetto = n == 1 and bool(g2.orphans())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DIFETTO PRESENTE" if difetto else "difetto assente")
sys.exit(1 if difetto else 0)
