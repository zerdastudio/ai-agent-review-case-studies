"""base_url on an anthropic provider is dropped with no warning: calls go to the SDK's default address."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
import llm_router
from llm_router import *
from llm_router import CircuitBreaker, KeyPool, RoleBudget
logging.getLogger("llm_router").addHandler(logging.NullHandler())
MSG = [{"role": "user", "content": "hello"}]


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def verdict(expected, got, good):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if not good else "no defect")
    return 0 if good else 1


def make(transport, chain, clock, cap=10.0, window=None, max_chain=5, threshold=1, pools=None, on_attempt=None, **spec):
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, **{"input_per_m": 1.0, "output_per_m": 10.0, **spec.get(k, {})})
              for k in chain}
    pools = pools or {}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: pools.get(k) or KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=clock.sleep)
                         for k in chain},
                  transports={"p-" + k: transport for k in chain}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def main(tmp):
    made = []
    class AsyncAnthropic:                 # stands in for the optional SDK's client: records how it is built
        def __init__(self, **kw):
            made.append(kw)
            async def create(**k):
                return NS(content=[NS(type="text", text="hi")], stop_reason="end_turn",
                          usage={"input_tokens": 1, "output_tokens": 1})
            self.messages = NS(create=create)
    sys.modules["anthropic"] = NS(AsyncAnthropic=AsyncAnthropic)
    conf = {"providers": {"p": {"transport": "anthropic", "base_url": "http://proxy.local/v1", "api_key_env": "K"}},
            "models": {"a": {"provider": "p", "input_per_m": 1.0, "output_per_m": 1.0}},
            "roles": {"r": {"chain": ["a"], "budget_usd": 1.0}}}
    router = build_router(conf, env={"K": "s"})
    asyncio.run(router.complete("r", MSG))
    used = made[0].get("base_url")
    warned = [w for w in router.warnings if "base_url" in w]
    return verdict("the client is built with base_url http://proxy.local/v1, or router.warnings says it was dropped",
                   f"client arguments {sorted(made[0])}, base_url {used!r}, warnings {router.warnings}", bool(used or warned))


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
