"""caso 05 — T4: l orologio e andato indietro, _valuta riporta _last ad adesso ma SOLO in memoria
(la ronda non salva se non apre). A ogni riavvio il cooldown riparte da capo: con riavvii piu
fitti del cooldown e una sorgente che tace, la busta in coda non si apre mai."""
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
    # sul disco: ultima apertura "nel futuro" (orologio poi tornato indietro), una busta che aspetta
    put("k1_tower.json", {"version": 1, "spec_key": "k1_tower", "source": "pyramid", "ts": T0,
                          "queue": [busta("A", T0)], "last_opened": T0 + 50_000,
                          "first_ts": T0, "discarded": 0})
    print("atteso : «the cooldown lasts its own length from this moment»: corretto a T0, cooldown 900s -> "
          "la ronda a T0+1000 APRE (e comunque entro pochi cooldown), anche se il processo riparte")
    ora = [T0]
    g = G.Garrison(catalogo=CAT, state_dir=tmp, orologio=lambda: ora[0])
    aperte, passi = 0, []
    assert g.patrol() == []                              # T0: la correzione T4 avviene qui (in memoria)
    disco = json.load(open(os.path.join(tmp, "k1_tower.json")))["last_opened"]
    for t in range(600, 6001, 600):                      # un riavvio ogni 600s, per 6000s (piu di 6 cooldown)
        ora[0] = T0 + t
        g = G.Garrison(catalogo=CAT, state_dir=tmp, orologio=lambda: ora[0])   # riavvio
        ora[0] = T0 + t + 400                            # ronda 400s dopo il riavvio: T0+1000, +1600, ...
        n = len(g.patrol())
        aperte += n
        passi.append(f"T0+{t + 400}:{n}")
    # controprova: SENZA riavvii la stessa ronda apre a T0+1000
    ora[0] = T0
    put("k1_tower.json", {"version": 1, "spec_key": "k1_tower", "source": "pyramid", "ts": T0,
                          "queue": [busta("A", T0)], "last_opened": T0 + 50_000,
                          "first_ts": T0, "discarded": 0})
    g = G.Garrison(catalogo=CAT, state_dir=tmp, orologio=lambda: ora[0])
    g.patrol(); ora[0] = T0 + 1000
    senza = len(g.patrol())
    print(f"ottenuto: last_opened sul disco dopo la correzione a T0 = T0+{disco - T0:.0f} (non salvata); "
          f"aperture in 6000s con un riavvio ogni 600s = {aperte} ({' '.join(passi)}); "
          f"controprova senza riavvii, ronda a T0+1000 -> {senza} apertura")
    difetto = aperte == 0 and senza == 1
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DIFETTO PRESENTE" if difetto else "difetto assente")
sys.exit(1 if difetto else 0)
