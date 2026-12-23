"""A misspelt limit or price in the file is dropped, and router.warnings says nothing."""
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
    conf = {"router": {"budget_usd": 0.02, "max_chian": 1},
            "providers": {"p": {"api_key_env": "K", "RPM": 1, "max_wait": 0}},
            "models": {"a": {"provider": "p", "input_per_m": 1.0, "output_per_m": 1.0, "reasoning_per_M": 60.0}},
            "roles": {"r": {"chain": ["a"], "Premium": ["a"]}}}
    fake = FakeTransport({"a": [Response("A")]})
    router = build_router(conf, env={"K": "s"}, transports={"p": fake})
    for _ in range(5):
        asyncio.run(router.complete("r", MSG))
    text = " ".join(router.warnings)
    silent = [k for k in ("max_chian", "RPM", "reasoning_per_M", "Premium") if k not in text]
    return verdict("the four misspelt keys are in router.warnings (max_chian, RPM, reasoning_per_M, Premium)",
                   f"not mentioned: {silent}; warnings {router.warnings}; 5 calls in a second sent {len(fake.calls)}", not silent)


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
