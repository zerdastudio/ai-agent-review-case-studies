"""_load cuts a saved queue at the ceiling: the envelopes cut are neither counted in `scartate`
nor logged, and the first save writes the file over without them."""
import json, logging, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import circle_garrison as cg

class Cattura(logging.Handler):
    def __init__(self): super().__init__(); self.righe = []
    def emit(self, r): self.righe.append((r.levelno, r.getMessage()))
h = Cattura(); cg.logger.addHandler(h); cg.logger.setLevel(logging.DEBUG); cg.logger.propagate = False

d = tempfile.mkdtemp()
rc = 0
try:
    fp = os.path.join(d, "k1_tower.json")
    coda = [{"ts": 10.0 + i, "source": "pyramid", "mittente": "k1", "payload": f"report-{i}"} for i in range(5)]
    with open(fp, "w") as f:
        json.dump({"version": 1, "spec_key": "k1_tower", "source": "pyramid", "ts": 20.0,
                   "queue": coda, "last_opened": 990.0, "first_ts": 10.0, "discarded": 0}, f)
    cat = {"k1_tower": types.SimpleNamespace(trigger_source="pyramid", trigger_batch=2,
                                             trigger_cooldown=900, trigger_max_wait=0, box="")}
    g = cg.Garrison(catalogo=cat, state_dir=d, tetto_buste=2, orologio=lambda: 1000.0)
    r = g.report()[0]
    detto = [m for lv, m in h.righe if lv >= logging.WARNING and ("scartat" in m or "dropped" in m or "entries" in m or "tetto" in m)]
    g.signal("pyramid", "k1_tower", "report-nuovo", mittente="k1")   # in cooldown: only saved
    sul_disco = [b["payload"] for b in json.load(open(fp))["queue"]]
    print("expected: 3 envelopes cut at load -> scartate >= 3 and a warning in the log")
    print(f"got: not_loaded={r['not_loaded']!r} in_coda={r['in_coda']} scartate={r['scartate']} "
          f"warnings about it={detto}")
    print(f"got: file after the next signal holds {sul_disco} (report-0..2 gone; counter on disk "
          f"= {json.load(open(fp))['discarded']})")
    if r["scartate"] < 3 and not detto:
        rc = 1
finally:
    cg.logger.removeHandler(h)
    shutil.rmtree(d, ignore_errors=True)
sys.exit(rc)
