#!/usr/bin/env python3
"""caso_11: un intero di piu' di 4300 cifre come giorni esce dal gancio prune_links() («Never raises»)
e dal setter Prince.keep_days (che «non prende» il valore e lo dice): days_or_none() lo rifiuta,
ma il messaggio lo formatta con !r e repr() di quell'intero solleva ValueError."""
import os, sys, shutil, tempfile, asyncio
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp(prefix="caso_11_")
rc = 0
try:
    import prince
    import circle_links
    circle_links.active = lambda: []          # collaboratore: nessun collegamento, niente disco
    huge = 10 ** 5000
    print("premessa: days_or_none(10**5000) ->", prince.days_or_none(huge), "(atteso None)")
    p = prince.Prince()
    print("atteso: prune_links(10**5000) restituisce {'removed': 0, 'errors': [...]} senza sollevare")
    try:
        out = asyncio.run(p.prune_links(huge))
        print("ottenuto: restituisce removed=%r, %d errore/i" % (out.get("removed"), len(out.get("errors", []))))
    except Exception as e:
        print("ottenuto: prune_links SOLLEVA %s: %s" % (type(e).__name__, str(e)[:90]))
        rc = 1
    print("atteso: p.keep_days = 10**5000 non viene preso, keep_days resta %g, nessuna eccezione" % prince.KEEP_DAYS)
    try:
        p.keep_days = huge
        print("ottenuto: nessuna eccezione, keep_days =", p.keep_days)
    except Exception as e:
        print("ottenuto: il setter SOLLEVA %s: %s" % (type(e).__name__, str(e)[:90]))
        rc = 1
    print("DIFETTO PRESENTE" if rc else "difetto assente")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(rc)
