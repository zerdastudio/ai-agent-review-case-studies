"""load/build_router(clock=fake) must drive breaker cooldowns and budget windows (README: every clock is a parameter)."""
import os, sys, tempfile, shutil
sys.path.insert(0, os.path.join(os.getcwd(), "src"))
sys.dont_write_bytecode = True
from llm_router.config import load_router
from llm_router import FakeTransport

class Clock:
    t = 1000.0
    def __call__(self): return self.t

tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "r.toml")
    with open(path, "w") as f:
        f.write('''[router]
breaker_threshold = 1
breaker_cooldown = 60
[providers.p]
api_key_env = ["K"]
[models.m]
provider = "p"
input_per_m = 1.0
output_per_m = 1.0
[roles.r]
chain = ["m"]
budget_usd = 1.0
window_hours = 1
''')
    clock = Clock()
    router = load_router(path, env={"K": "secret"}, transports={"p": FakeTransport({})}, clock=clock)
    router.breaker.failure("m")
    clock.t += 61                       # past the cooldown, on the clock given to the router
    verdict = router.breaker.peek("m")
    b = router.budgets["r"]; b._roll() if False else None
    b.add(0.5); clock.t += 3601         # past the budget window on the same clock
    print("expected: breaker peek == 'probe' and budget spent == 0.0 after the given clock moved on")
    print(f"got: breaker peek == {verdict!r}, budget spent == {b.spent}, resets_in == {b.resets_in()}")
    sys.exit(1 if (verdict != "probe" or b.spent != 0.0) else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
