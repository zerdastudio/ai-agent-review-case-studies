"""A model whose breaker is open when a request starts is never tried by that request, even when its cooldown
ends while the request is still on an earlier model. CHANGELOG 2.1.1: "The breaker is read just before each model
is called, not once when the request starts"."""
import asyncio, os, shutil, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from llm_router import (ChainExhausted, CircuitBreaker, KeyPool, ModelSpec, Response, RoleBudget, Router,  # noqa
                        Usage)

tmp = tempfile.mkdtemp()
try:
    class Clock:
        t = 1000.0
        def __call__(self): return self.t
        async def sleep(self, s): self.t += s
    clock = Clock()
    models = {k: ModelSpec(k, f"p-{k}", k, input_per_m=1.0, output_per_m=1.0) for k in ("a", "b")}
    calls = []

    async def a(spec, key, messages, room):      # slow, then fails: 70 s pass, more than b's cooldown
        calls.append("a"); clock.t += 70
        raise RuntimeError("a broke")

    async def b(spec, key, messages, room):
        calls.append("b")
        return Response("B answers", Usage(input=10, output=10))

    breaker = CircuitBreaker(3, 60, clock=clock)
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0, 3600, clock=clock)},
                    pools={p: KeyPool(p, [(p, "s-" + p)], clock=clock, sleep=clock.sleep) for p in ("p-a", "p-b")},
                    transports={"p-a": a, "p-b": b}, breaker=breaker, clock=clock)
    for _ in range(3):
        breaker.failure("b")                      # b opens at t=1000, cooldown 60 s: its trial is due at t=1060
    try:
        got = asyncio.run(router.complete("r", [{"role": "user", "content": "hi"}])).key
    except ChainExhausted as e:
        got = f"ChainExhausted ({e})"
    print("breaker verdict for b when a failed (t=%.0f): %s" % (clock.t, breaker.peek("b")))
    print("expected: b is read just before its turn, gets its one trial and answers -> key 'b'")
    print(f"got:      calls={calls}, result={got}")
    sys.exit(0 if got == "b" else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
