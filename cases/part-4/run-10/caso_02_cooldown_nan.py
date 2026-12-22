"""A watch whose cooldown is NaN is accepted (Watch.__post_init__ checks the type and `< 0` only),
and then `_valuta` applies no cooldown at all (`w.cooldown > 0` is False for NaN): two envelopes
one second apart open TWO circles. A negative cooldown is refused at construction; NaN is not."""
import math, os, shutil, sys, tempfile, types
sys.path.insert(0, os.getcwd())
import circle_garrison

tmp = tempfile.mkdtemp()
try:
    t = [1000.0]
    voce = types.SimpleNamespace(trigger_source="pyramid", trigger_batch=1,
                                 trigger_cooldown=float("nan"), trigger_max_wait=0.0, box="b")
    try:
        g = circle_garrison.Garrison(catalogo={"k": voce}, state_dir=os.path.join(tmp, "state"),
                                     orologio=lambda: t[0], monotono=lambda: t[0])
    except ValueError as e:
        print(f"expected: refused at construction, or one opening; got: refused ({e})")
        sys.exit(0)
    first = g.signal("pyramid", "k", {"n": 1})
    t[0] += 1.0
    second = g.signal("pyramid", "k", {"n": 2})
    opened = [x is not None for x in (first, second)]
    print("watch accepted with cooldown", g.watches()["k"].cooldown)
    print("expected: the watch refused at construction (like a negative cooldown), or the 2nd envelope held")
    print(f"got: openings at t=1000 and t=1001 -> {opened}; avvisi={g.report()[0]['avvisi']}")
    defect = all(opened)
    print("DEFECT: two openings one second apart under a declared cooldown" if defect else "no defect")
    sys.exit(1 if defect else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
