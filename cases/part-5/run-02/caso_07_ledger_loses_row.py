"""JsonlLedger loses the row of an attempt whose error text has a lone surrogate."""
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

import shutil, tempfile

async def main():
    folder = tempfile.mkdtemp()
    try:
        path = os.path.join(folder, "attempts.jsonl")
        # a file name with a non-UTF-8 byte, as os.fsdecode gives it, inside an ordinary error message
        a = FakeTransport({"a": [OSError("cannot read certificate " + os.fsdecode(b"/etc/ca-\xff.pem"))]})
        b = FakeTransport({"b": [Response("B")]})
        router = make({"a": a, "b": b}, ["a", "b"], Clock())
        router.on_attempt = JsonlLedger(path)
        res = await router.complete("r", MSG)
        with open(path, encoding="utf-8") as f:
            rows = f.read().splitlines()
        print(f"expected: {len(res.attempts)} rows, one per attempt")
        print(f"got: {len(rows)} row(s); attempts were", [(x.key, x.outcome) for x in res.attempts])
        return 1 if len(rows) != len(res.attempts) else 0
    finally:
        shutil.rmtree(folder)

sys.exit(asyncio.run(main()))
