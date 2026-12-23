"""build_router/load_router accept clock= and pass it to Router, but the breaker and the budget windows the
loader builds keep the real clock: a router built from a file cannot be driven by the injected clock."""
import asyncio, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from llm_router import FakeTransport, Response, TransportError, Usage, load_router, BudgetExhausted

tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "router.toml")
    with open(path, "w") as f:
        f.write('''[router]
breaker_threshold = 1
breaker_cooldown = 60
window_hours = 1
[providers.p]
api_key_env = ["K"]
[models.a]
provider = "p"
input_per_m = 1.0
output_per_m = 1.0
max_output_tokens = 100
[roles.r]
chain = ["a"]
budget_usd = 0.0003
''')

    class Clock:
        t = 1000.0
        def __call__(self): return self.t
    clock = Clock()
    ft = FakeTransport({"a": [TransportError("boom", status=400), Response("x", Usage(input=10, output=10))]})
    router = load_router(path, env={"K": "secret"}, transports={"p": ft}, clock=clock)
    msg = [{"role": "user", "content": "hi"}]

    async def main():
        try:
            await router.complete("r", msg)
        except Exception:
            pass                                   # model a fails once: breaker (threshold 1) opens at clock t=1000
        clock.t += 61                              # the injected clock passes the 60 s cooldown
        verdict = router.breaker.peek("a")
        # budget: a successful call spends; then the injected clock passes the 1 h window
        r = await router.complete("r", msg)
        clock.t += 3601
        window_left = router.budgets["r"].resets_in()
        return verdict, window_left
    verdict, window_left = asyncio.run(main())
    print("expected: breaker half-open ('probe') after the injected clock moved 61 s; got:", verdict)
    print("expected: budget window over after the injected clock moved 3601 s (resets_in 0.0 or None); got:", window_left)
    bad = verdict != "probe" or (window_left not in (None, 0.0))
    print("DEFECT PRESENT" if bad else "no defect")
    sys.exit(1 if bad else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
