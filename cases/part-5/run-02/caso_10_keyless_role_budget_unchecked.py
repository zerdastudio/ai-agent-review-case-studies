"""A role whose key is not set yet is skipped before its budget is checked."""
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

from llm_router import build_router

def conf(**bad):
    model = lambda p: {"provider": p, "model": "m", "input_per_m": 1.0, "output_per_m": 1.0}
    provider = lambda var: {"api_key_env": [var]}
    return {"providers": {"here": provider("KEY_HERE"), "later": provider("KEY_LATER")},
            "models": {"a": model("here"), "b": model("later")},
            "roles": {"main": {"chain": ["a"], "budget_usd": 1.0}, "extra": {"chain": ["b"], **bad}}}

def build(c, env):
    try:
        r = build_router(c, env=env)
    except ValueError as e:
        return f"refused: {e}"
    return f"built, roles {r.roles}"

found = False
for label, bad in [("no budget_usd", {}), ("budget_usd = -5", {"budget_usd": -5}),
                   ("window_hours = -1", {"budget_usd": 1, "window_hours": -1})]:
    today = build(conf(**bad), {"KEY_HERE": "k1"})
    later = build(conf(**bad), {"KEY_HERE": "k1", "KEY_LATER": "k2"})
    print(f"role 'extra' with {label}\n   expected, key not set: refused\n   got, key not set: {today}\n"
          f"   got, key set:     {later}")
    found |= today.startswith("built") and later.startswith("refused")
sys.exit(1 if found else 0)
