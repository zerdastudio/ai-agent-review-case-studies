"""A content-filtered reply counts against the model's breaker."""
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

from types import SimpleNamespace as NS

class Client:
    def __init__(self): self.chat = NS(completions=self)
    async def create(self, messages, **kw):
        bad = "forbidden" in messages[0]["content"]
        return NS(choices=[NS(message=NS(content=None if bad else "fine", refusal=None),
                              finish_reason="content_filter" if bad else "stop")],
                  usage={"prompt_tokens": 10, "completion_tokens": 0 if bad else 5})

async def main():
    a = OpenAICompatTransport(client_factory=lambda k, u: Client())
    b = FakeTransport({"b": [Response("B")]})
    router = make({"a": a, "b": b}, ["a", "b"], Clock())
    for _ in range(3):
        first = await router.complete("r", [{"role": "user", "content": "forbidden"}])
    res = await router.complete("r", MSG)
    print("expected: the provider's filter refuses the request; a's breaker is untouched and a serves the next one")
    print("got: filtered outcome", first.attempts[0].outcome, "| breaker", router.breaker.snapshot(),
          "| harmless request served by", res.key)
    return 1 if res.key != "a" else 0

sys.exit(asyncio.run(main()))
