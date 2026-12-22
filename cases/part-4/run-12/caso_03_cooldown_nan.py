"""Watch accepts cooldown=NaN (nan<0 is False): the watch has NO cooldown and opens twice in a
row; report() shows cooldown nan. _moment refuses NaN in a state file, Watch does not."""
import os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import circle_garrison as cg

d = tempfile.mkdtemp()
rc = 0
try:
    cat = {"k1_tower": types.SimpleNamespace(trigger_source="pyramid", trigger_batch=1,
                                             trigger_cooldown=float("nan"), trigger_max_wait=0, box="")}
    print("expected: ValueError at construction ('cooldown' must be a number of seconds)")
    try:
        t = [1000.0]
        g = cg.Garrison(catalogo=cat, state_dir=d, orologio=lambda: t[0])
        a = g.signal("pyramid", "k1_tower", "uno")
        t[0] += 1.0
        b = g.signal("pyramid", "k1_tower", "due")
        print(f"got: accepted; cooldown in report = {g.report()[0]['cooldown']!r}; "
              f"first opening={a is not None}, second opening one second later={b is not None}")
        rc = 1
    except ValueError as e:
        print("got: refused —", e)
finally:
    shutil.rmtree(d, ignore_errors=True)
sys.exit(rc)
