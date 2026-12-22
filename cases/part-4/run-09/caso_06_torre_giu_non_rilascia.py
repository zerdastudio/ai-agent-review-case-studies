"""caso 06 — prince.queue_opening: un'apertura che non si puo' costruire, con la Torre che non
risponde. `tower.report_failure` li' NON e' protetto (lo e' in _refuse_inbound e _report_dropped):
l'eccezione esce da queue_opening PRIMA di _release_opening e la ricevuta resta viva."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
root = os.path.realpath(os.path.join(tmp, "links_mail"))
os.environ.update(CIRCLE_LINKS="outpost:outpost_commands", CIRCLE_LINKS_MAIL_ROOT=root,
                  OUTPOST_MAIL_DIR=os.path.join(root, "outpost"))
import circle_links, prince
from circle_garrison import Opening
circle_links.reset()
difetto = False


class TorreGiu:
    async def report_failure(self, *a, **k):
        raise OSError("the Tower's disk is full")


class TorreSu:
    def __init__(self):
        self.voci = []

    async def report_failure(self, *a, **k):
        self.voci.append(k.get("reason"))


def prepara(nome):
    """Una ricevuta viva in k2/received/ che non si rilegge (troncata): l'apertura non si costruisce."""
    k2 = os.path.join(root, "outpost", "k2")
    for d in (k2, os.path.join(k2, "received")):
        os.makedirs(d, exist_ok=True)
        os.chmod(d, 0o700)
    with open(os.path.join(k2, "received", nome), "wb") as f:
        f.write(b"{")
    return Opening(spec_key="outpost_report", source="pyramid", box="kingdom",
                   buste=({"ts": 1.0, "source": "pyramid", "mittente": "outpost", "payload": {"receipt": nome}},),
                   motivo="batch 1 pieno", ts=1.0)


def dove(nome):
    k2 = os.path.join(root, "outpost", "k2")
    return [d for d in ("received", "done") if os.path.exists(os.path.join(k2, d, nome))]


async def prova(torre, nome):
    p = prince.Prince(monk=None, tower=torre, garrison=None, session_queue=asyncio.Queue())
    ap = prepara(nome)
    try:
        esito = f"ritorna {await p.queue_opening(ap)}"
    except Exception as e:
        esito = f"SOLLEVA {type(e).__name__}: {e}"
    return esito, dove(nome)

try:
    print("write_root:", circle_links.write_root("outpost"))
    su = TorreSu()
    esito_su, dove_su = asyncio.run(prova(su, "aa-su-r.json"))
    esito_giu, dove_giu = asyncio.run(prova(TorreGiu(), "aa-giu-r.json"))
    print("atteso : apertura non costruibile -> «ALL its receipts are RELEASED» (ricevuta in done/), con la Torre su o giu'")
    print(f"ottenuto (Torre su ): queue_opening {esito_su}; Torre={su.voci}; ricevuta in {dove_su}")
    print(f"ottenuto (Torre giu): queue_opening {esito_giu}; ricevuta in {dove_giu}")
    difetto = dove_su == ["done"] and dove_giu != ["done"]
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DIFETTO PRESENTE" if difetto else "difetto assente")
sys.exit(1 if difetto else 0)
