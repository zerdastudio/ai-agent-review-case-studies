"""Token counts written as decimal strings are read as zero, silently."""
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
    async def create(self, **kw):
        return NS(choices=[NS(message=NS(content="hello", refusal=None), finish_reason="stop")],
                  usage={"prompt_tokens": "100000.0", "completion_tokens": "100000.0"})

async def main():
    warned = []
    class H(logging.Handler):
        def emit(self, r): warned.append(r.getMessage())
    logging.disable(logging.NOTSET)
    logging.getLogger("llm_router").addHandler(H())
    t = OpenAICompatTransport(client_factory=lambda k, u: Client())
    router = make({"a": t}, ["a"], Clock())
    res = await router.complete("r", MSG)
    print("expected: cost $1.100000 (100000 in at $1/M, 100000 out at $10/M); a string count is a number")
    print(f"got: cost ${res.request_cost:.6f}, role spent ${res.role_spent:.6f}, usage {res.usage}, warnings {warned}")
    return 1 if res.role_spent == 0 else 0

sys.exit(asyncio.run(main()))
