"""Result.role_spent reports a window that has already ended."""
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from llm_router import *
from llm_router.base import ModelSpec, Response, Usage, TransportError, ChainExhausted
from llm_router.budget import RoleBudget
from llm_router.limits import KeyPool, CircuitBreaker
from llm_router.router import Router
from llm_router.transports import FakeTransport, OpenAICompatTransport

MSG = [{"role": "user", "content": "hi"}]

class Clock:
    t = 1000.0
    def __call__(self): return self.t

def make(transports, chain, clock, *, rpm=None, max_chain=5, cap=10.0, window=3600, threshold=3):
    models = {k: ModelSpec(k, "p-" + k, k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    pools = {"p-" + k: KeyPool("p-" + k, [(k, "secret-" + k)], rpm=rpm, max_wait=0, clock=clock) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools=pools, transports={"p-" + k: transports[k] for k in chain}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), clock=clock)

async def main():
    clock = Clock()
    a = FakeTransport({"a": [Response("part", Usage(input=1000, output=1000), "length")]})
    async def b(spec, key, messages, room):
        clock.t += 200                          # the window (100s) ends during this failing call
        raise TransportError("b down", status=400)
    router = make({"a": a, "b": b}, ["a", "b"], clock, window=100)
    res = await router.complete("r", MSG)
    budget = router.budgets["r"]
    budget.is_open()                            # rolls the window, as any reading of it does
    print("expected: role_spent = the spending of the current window after the request = $0.000000")
    print(f"got: role_spent ${res.role_spent:.6f}; the current window holds ${budget.spent:.6f}")
    return 1 if abs(res.role_spent - budget.spent) > 1e-12 else 0

sys.exit(asyncio.run(main()))
