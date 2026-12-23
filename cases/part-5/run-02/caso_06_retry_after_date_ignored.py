"""A retry-after sent as an HTTP date is ignored: the key goes back too early."""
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

from email.utils import formatdate
import time
from types import SimpleNamespace as NS

calls = []
class RateLimited(Exception):
    status_code = 429
    def __init__(self):
        self.response = NS(headers={"retry-after": formatdate(time.time() + 3600, usegmt=True)})

class Client:
    def __init__(self): self.chat = NS(completions=self)
    async def create(self, **kw):
        calls.append(1)
        raise RateLimited()

async def main():
    clock = Clock()
    a = OpenAICompatTransport(client_factory=lambda k, u: Client())
    b = FakeTransport({"b": [Response("B")]})
    router = make({"a": a, "b": b}, ["a", "b"], clock)
    await router.complete("r", MSG)
    clock.t += 31
    await router.complete("r", MSG)
    print("expected: the key rests for the hour the provider asked; 1 request sent on it")
    print(f"got: {len(calls)} requests sent on it, the second 31s after the 429")
    return 1 if len(calls) > 1 else 0

sys.exit(asyncio.run(main()))
