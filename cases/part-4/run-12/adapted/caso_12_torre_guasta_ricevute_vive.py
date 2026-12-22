#!/usr/bin/env python3
"""caso_12: queue_opening() con un'apertura che non si costruisce e una Torre che solleva:
l'eccezione esce da queue_opening e le ricevute dell'apertura NON vengono rilasciate
(restano vive in k2/received/). Controprova: con una Torre che funziona vengono rilasciate."""
import os, sys, shutil, tempfile, asyncio, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp(prefix="caso_12_")
rc = 0
try:
    import prince
    import circle_links
    LINK = "outpost"
    circle_links.write_root = lambda name: (tmp, "")       # collaboratore: la radice e' la cartella temporanea

    class Garrison:                                          # collaboratore: non ha niente da dire
        def report(self): return []
        def queued(self): return {}
        def orphans(self): return {}
    class TorreGuasta:
        async def report_failure(self, *a, **k): raise RuntimeError("la Torre non risponde")
    class TorreBuona:
        def __init__(self): self.n = 0
        async def report_failure(self, *a, **k): self.n += 1

    def prova(tower, receipt):
        rec = os.path.join(tmp, LINK, prince.K2_DIR, prince.RECEIVED)
        os.makedirs(rec, mode=0o700, exist_ok=True)
        os.chmod(os.path.join(tmp, LINK, prince.K2_DIR), 0o700)
        with open(os.path.join(rec, receipt), "w") as f:
            f.write('{"payload": {"report": "x"}}')
        # un'apertura di un cerchio senza regola di fusione: request_from_opening solleva (KeyError)
        opening = types.SimpleNamespace(spec_key="senza_regola", payloads=[{"receipt": receipt}],
                                        mittenti=[LINK], buste=[object()], ts=1.0, box="b")
        p = prince.Prince(tower=tower, garrison=Garrison(), session_queue=asyncio.Queue())
        raised = ""
        try:
            asyncio.run(p.queue_opening(opening))
        except Exception as e:
            raised = "%s: %s" % (type(e).__name__, e)
        live = os.path.exists(os.path.join(rec, receipt))
        done = os.path.exists(os.path.join(tmp, LINK, prince.K2_DIR, prince.DONE, receipt))
        return raised, live, done

    r0 = prova(TorreBuona(), "a.json")
    print("controprova (Torre che funziona): solleva=%r viva=%s rilasciata=%s" % r0)
    if r0 != ("", False, True):
        print("PREMESSA NON VALIDA: la controprova non rilascia"); sys.exit(2)
    print("atteso (Torre che solleva): nessuna eccezione, ricevuta rilasciata in k2/done/")
    r1 = prova(TorreGuasta(), "b.json")
    print("ottenuto: solleva=%r viva=%s rilasciata=%s" % r1)
    if r1[0] or r1[1] or not r1[2]:
        rc = 1
    print("DIFETTO PRESENTE" if rc else "difetto assente")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(rc)
