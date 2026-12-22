"""An ORPHAN state file (a circle not watched today) whose queue holds an entry that is not an
envelope is counted as read WHOLE: loaded_whole stays True, load_problems is empty, and queued()
silently shows fewer entries than the file holds. The very same queue in a WATCHED file sets
loaded_whole False. release_at_start() trusts loaded_whole to release live receipts."""
import json, os, shutil, sys, tempfile, types
sys.path.insert(0, os.getcwd())
import circle_garrison

QUEUE = [{"ts": 1.0, "source": "pyramid", "mittente": "outpost", "payload": {"receipt": "a.json"}},
         "b.json"]


def load(key_in_file):
    d = tempfile.mkdtemp(dir=tmp)
    with open(os.path.join(d, f"{key_in_file}.json"), "w") as f:
        json.dump({"version": circle_garrison.STATE_VERSION, "spec_key": key_in_file, "source": "pyramid",
                   "ts": 1.0, "queue": QUEUE, "last_opened": None, "first_ts": 1.0, "discarded": 0}, f)
    voce = types.SimpleNamespace(trigger_source="pyramid", trigger_batch=5, trigger_cooldown=60.0,
                                 trigger_max_wait=600.0, box="b")
    return circle_garrison.Garrison(catalogo={"watched": voce}, state_dir=d, orologio=lambda: 2.0,
                                    monotono=lambda: 2.0)


tmp = tempfile.mkdtemp()
try:
    gw = load("watched")
    go = load("old_circle")
    print(f"watched file: loaded_whole={gw.loaded_whole} problems={gw.load_problems}")
    print(f"orphan file : loaded_whole={go.loaded_whole} problems={go.load_problems} "
          f"queued={ {k: len(v) for k, v in go.queued().items() if v} } of {len(QUEUE)} entries in the file")
    print("expected: the orphan file, like the watched one, is NOT read whole (an entry that is not an envelope)")
    defect = (not gw.loaded_whole) and go.loaded_whole
    print("DEFECT: the orphan with a non-envelope entry counts as read whole" if defect else "no defect")
    sys.exit(1 if defect else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
