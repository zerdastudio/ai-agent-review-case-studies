"""An Anthropic answer cut short by the context window is returned as complete."""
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
from llm_router.transports import AnthropicTransport

class Client:
    def __init__(self): self.messages = self
    async def create(self, **kw):
        return NS(content=[NS(type="text", text="The three causes are: first, the")],
                  stop_reason="model_context_window_exceeded", usage={"input_tokens": 100, "output_tokens": 8})

async def main():
    a = AnthropicTransport(client_factory=lambda k: Client())
    b = FakeTransport({"b": [Response("the whole answer")]})
    router = make({"a": a, "b": b}, ["a", "b"], Clock())
    res = await router.complete("r", MSG)
    print("expected: a's text is cut short, so b is tried and serves")
    print(f"got: served by {res.key}, truncated={res.truncated}, text={res.text!r}, "
          f"outcomes {[(x.key, x.outcome) for x in res.attempts]}")
    return 1 if res.key == "a" and not res.truncated else 0

sys.exit(asyncio.run(main()))
