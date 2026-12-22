"""caso 07 — il salvataggio del Garrison fallisce su una busta che ASPETTA (cooldown): signal()
ritorna None, il Principe la prende per «held, no opening yet», chiude la presa (_settle) e non dice
niente in Torre. La busta e' solo in memoria. Al riavvio (disco tornato) nessuna coda nomina la
ricevuta: release_at_start la rilascia e il rapporto non apre mai un cerchio. Un rapporto perso.
NOTA ONESTA: la perdita «salvataggio fallito, poi un arresto» il DESIGN_3c la dichiara («Cosa non
chiude»). Quello che NON dichiara: la Torre non dice mai `garrison_state_not_saved` se dietro non
aspetta un'altra busta, e la P85 dice all'operatore «si perde tempo, non rapporti»."""
import asyncio, json, logging, os, shutil, sys, tempfile, time
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
root = os.path.realpath(os.path.join(tmp, "links_mail"))
stato = os.path.join(tmp, "garrison")
os.environ.update(CIRCLE_LINKS="outpost:outpost_commands", CIRCLE_LINKS_MAIL_ROOT=root,
                  OUTPOST_MAIL_DIR=os.path.join(root, "outpost"), CIRCLE_GARRISON_STATE=stato)
os.chdir(tmp)                                            # un percorso relativo di default cade qui, non nel repo
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import circle_links, prince, circle_garrison as G
circle_links.reset()
difetto = False


class Monaco:
    async def get_reunion(self, box):
        return {"reunion_id": box}


class Torre:
    def __init__(self):
        self.voci = []

    async def report_failure(self, categoria, slug="", reason="", detail=None, **k):
        self.voci.append(reason)


def cartella(nome):
    d = os.path.join(root, "outpost", "k2", nome)
    return sorted(os.listdir(d)) if os.path.isdir(d) else []


try:
    os.makedirs(stato)
    adesso = time.time()
    # lo stato di prima: un cerchio aperto 10 secondi fa (cooldown 300s), coda vuota. Letto per intero.
    with open(os.path.join(stato, "outpost_report.json"), "w") as f:
        json.dump({"version": 1, "spec_key": "outpost_report", "source": "pyramid", "ts": adesso - 10,
                   "queue": [], "last_opened": adesso - 10, "first_ts": None, "discarded": 0}, f)
    # Outpost pubblica un rapporto
    to_k2 = os.path.join(root, "outpost", "to_k2")
    os.makedirs(to_k2)
    with open(os.path.join(to_k2, "20261220T230000Z-r1.json"), "w") as f:
        json.dump({"kind": "report", "payload": {"report": "il rapporto che non si deve perdere"}}, f)

    # ── il Drago di prima: il disco dello stato non salva (qui: la cartella non e' scrivibile / non c'e')
    g1 = G.Garrison(state_dir=stato)
    torre1, coda1 = Torre(), asyncio.Queue()
    p1 = prince.Prince(monk=Monaco(), tower=torre1, garrison=g1, session_queue=coda1)
    p1.release_at_start()
    via = stato + ".via"
    if os.geteuid() != 0:
        os.chmod(stato, 0o500)
    else:
        os.rename(stato, via)
    n1 = asyncio.run(p1.relay_inbound())
    riga = [r for r in g1.report() if r["spec_key"] == "outpost_report"][0]
    print(f"giro col disco che non salva: accodate={n1} in_coda(memoria)={riga['in_coda']} unsaved={riga['unsaved']} "
          f"to_k2={sorted(os.listdir(to_k2))} taken={cartella('taken')} received={cartella('received')} "
          f"refused={cartella('refused')} Torre={torre1.voci}")
    # ── il disco torna, K2 riparte (prima che il cooldown scada: nessun salvataggio riuscito in mezzo)
    if os.geteuid() != 0:
        os.chmod(stato, 0o700)
    else:
        os.rename(via, stato)
    g2 = G.Garrison(state_dir=stato)
    torre2, coda2 = Torre(), asyncio.Queue()
    p2 = prince.Prince(monk=Monaco(), tower=torre2, garrison=g2, session_queue=coda2)
    note = p2.release_at_start()
    ora = [time.time() + 400]                            # il cooldown e' scaduto: se la busta ci fosse, la ronda aprirebbe
    g2._now = lambda: ora[0]
    n2 = asyncio.run(p2.relay_inbound()) + asyncio.run(p2.patrol())
    in_coda2 = sum(len(q) for q in g2.queued().values())
    print("atteso : P85 «Se il Garrison non riesce a salvare … (`garrison_state_not_saved`, una volta). Si perde tempo, non "
          "rapporti»: la Torre dice `garrison_state_not_saved` nel giro del guasto, e dopo il riavvio il rapporto e' ancora "
          "di qualcuno (to_k2/, una coda, un cerchio accodato)")
    print(f"ottenuto: loaded_whole={g2.loaded_whole} note dell'avvio={[(x['reason'], x.get('released')) for x in note]} "
          f"in_coda={in_coda2} cerchi accodati dopo il cooldown={n2} to_k2={sorted(os.listdir(to_k2))} "
          f"received={cartella('received')} done={cartella('done')} Torre(prima)={torre1.voci} Torre(dopo)={torre2.voci}")
    perso = (n1 == 0 and n2 == 0 and in_coda2 == 0 and not os.listdir(to_k2) and not cartella("received")
             and len(cartella("done")) == 1)
    difetto = perso and riga["unsaved"] and "garrison_state_not_saved" not in torre1.voci
finally:
    os.chdir(REPO)
    for d in (stato,):
        if os.path.isdir(d):
            os.chmod(d, 0o700)
    shutil.rmtree(tmp, ignore_errors=True)
print("DIFETTO PRESENTE" if difetto else "difetto assente")
sys.exit(1 if difetto else 0)
