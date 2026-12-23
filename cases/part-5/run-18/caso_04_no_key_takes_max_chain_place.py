"""A model skipped because no key of its provider is free (nothing is sent) still takes a place in max_chain, so a
later model that could answer is never called."""
import asyncio, os, shutil, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from llm_router import (ChainExhausted, CircuitBreaker, KeyPool, ModelSpec, Response, RoleBudget, Router,  # noqa
                        TransportError, Usage)

tmp = tempfile.mkdtemp()
try:
    class Clock:
        t = 1000.0
        def __call__(self): return self.t
        async def sleep(self, s): self.t += s
    clock = Clock()
    models = {k: ModelSpec(k, f"p-{k}", k, input_per_m=1.0, output_per_m=1.0) for k in ("a", "b", "c")}
    sent = []

    def transport(name, outcome):
        async def call(spec, key, messages, room):
            sent.append(name)
            if isinstance(outcome, Exception):
                raise outcome
            return Response(outcome, Usage(input=10, output=10))
        return call

    pools = {
        "p-a": KeyPool("p-a", [("A", "sa")], rpm=1, max_wait=0, clock=clock, sleep=clock.sleep),  # 1 request/min
        "p-b": KeyPool("p-b", [("B", "sb")], clock=clock, sleep=clock.sleep),
        "p-c": KeyPool("p-c", [("C", "sc")], clock=clock, sleep=clock.sleep),
    }
    asyncio.run(pools["p-a"].acquire(1))     # another request used a's only key this minute
    router = Router(models=models, chains={"r": ["a", "b", "c"]}, budgets={"r": RoleBudget(1.0, 3600, clock=clock)},
                    pools=pools, transports={"p-a": transport("a", "A"),
                                             "p-b": transport("b", TransportError("HTTP 400", status=400)),
                                             "p-c": transport("c", "C answers")},
                    max_chain=2, breaker=CircuitBreaker(3, 60, clock=clock), clock=clock)
    try:
        res = asyncio.run(router.complete("r", [{"role": "user", "content": "hi"}]))
        got = f"key={res.key}, attempts={[(x.key, x.outcome) for x in res.attempts]}"
        ok = res.key == "c"
    except ChainExhausted as e:
        got = f"ChainExhausted, attempts={[(x.key, x.outcome) for x in e.attempts]}"
        ok = False
    print("expected (max_chain=2): a has no free key and is skipped (nothing sent), b fails, c is called -> 'c'")
    print(f"got:      models sent a request: {sent}; {got}")
    sys.exit(0 if ok else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
