"""caso_30: a Watch whose cooldown is NaN is accepted by Watch.__post_init__ (isinstance float, and
NaN < 0 is False), and then _valuta's `trascorso < w.cooldown` is False for ever: the watch opens a
paid circle at EVERY envelope, inside what was declared as a cooldown. The same hole is in the monotonic
check (`dato < w.cooldown`). A cooldown that is not a finite number of seconds must be refused at construction."""
import os, sys, shutil, tempfile, math
sys.path.insert(0, os.getcwd())
import circle_garrison as cg

tmp = tempfile.mkdtemp(prefix="caso30_")
try:
    class Spec:   # the catalogue entry the Garrison derives a watch from
        trigger_source = None
    src = next(iter(cg.SORGENTI))
    clock = [1000.0]
    try:
        w = cg.Watch(spec_key="x", source=src, batch=1, cooldown=float("nan"))
    except ValueError as e:
        print("expected: NaN cooldown refused at construction\ngot: refused:", e)
        sys.exit(0)
    g = cg.Garrison(catalogo={}, state_dir=os.path.join(tmp, "st"), orologio=lambda: clock[0],
                    monotono=lambda: clock[0])
    g._watches["x"] = w; g._queues["x"] = []
    opens = 0
    for i in range(3):
        clock[0] += 1.0
        if g.signal(src, "x", payload={"i": i}) is not None:
            opens += 1
    print("expected: a declared cooldown holds: at most 1 opening in 3 seconds (or the NaN refused)")
    print(f"got: Watch(cooldown=nan) accepted; {opens} openings in 3 seconds, one second apart")
    sys.exit(1 if opens > 1 else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
