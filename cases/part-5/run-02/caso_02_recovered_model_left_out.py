"""A model whose cooldown ends while the request is on an earlier one is never tried."""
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
    async def a(spec, key, messages, room):
        clock.t += 120                          # a slow failure: b's 60s cooldown ends meanwhile
        raise TransportError("a down", status=400)
    b = FakeTransport({"b": [Response("B")]})
    router = make({"a": a, "b": b}, ["a", "b"], clock, threshold=1)
    router.breaker.failure("b")                 # b is open when the request starts
    print("expected: b's breaker is read just before its turn; it is then due its trial, so b serves")
    try:
        res = await router.complete("r", MSG)
    except ChainExhausted as e:
        print("got: ChainExhausted", [(x.key, x.outcome) for x in e.attempts],
              "- breaker verdict for b now:", router.breaker.peek("b"))
        return 1
    print("got:", res.key)
    return 0

sys.exit(asyncio.run(main()))
