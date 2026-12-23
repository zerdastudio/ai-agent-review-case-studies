"""A CancelledError from inside a transport is taken for the request being cancelled."""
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
    async def a(spec, key, messages, room):
        inner = asyncio.get_running_loop().create_future()   # something the transport waits on...
        inner.cancel()                                       # ...gets cancelled (a connection being closed, say)
        await inner
    b = FakeTransport({"b": [Response("B")]})
    router = make({"a": a, "b": b}, ["a", "b"], Clock())
    rows = []
    router.on_attempt = rows.append
    print("expected: a's call failed, not the request: outcome 'error' for a, then b serves")
    try:
        res = await router.complete("r", MSG)
    except asyncio.CancelledError:
        print("got: complete() raised CancelledError; requests to cancel this task:",
              asyncio.current_task().cancelling())
        print("     ledger:", [(x.key, x.outcome, x.error) for x in rows], "| b calls:", len(b.calls),
              "| breaker:", router.breaker.snapshot())
        return 1
    print("got: served by", res.key, [(x.key, x.outcome) for x in res.attempts])
    return 0

sys.exit(asyncio.run(main()))
