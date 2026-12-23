"""A role whose provider has no key yet is dropped before its budget is checked."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import llm_router
from llm_router import *
from types import SimpleNamespace as NS

TMP = tempfile.mkdtemp()
logging.getLogger("llm_router").addHandler(logging.NullHandler())


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def router(transport, chain, clock, window=3600.0, cap=10.0, **kw):
    """One provider and one key per model, $1 / $10 per million tokens."""
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    kw.setdefault("breaker", CircuitBreaker(3, 60, clock=clock))
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=clock.sleep) for k in chain},
                  transports={"p-" + k: transport for k in chain}, clock=clock, **kw)


MSG = [{"role": "user", "content": "hello"}]


def verdict(expected, got, defect):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    return 1 if defect else 0


def main():
    conf = {"providers": {"p": {"api_key_env": "P"}, "q": {"api_key_env": "Q"}},
            "models": {"a": {"provider": "p", "input_per_m": 1, "output_per_m": 1},
                       "b": {"provider": "q", "input_per_m": 1, "output_per_m": 1}},
            "roles": {"good": {"chain": ["a"], "budget_usd": 1.0},
                      "bad": {"chain": ["b"], "budget_usd": -5}}}
    def build(env):
        try:
            return "accepted; warnings: " + str(build_router(conf, env=env).warnings)
        except ValueError as e:
            return f"ValueError: {e}"
    without, with_key = build({"P": "x"}), build({"P": "x", "Q": "y"})
    print("the day Q is set:", with_key)
    return verdict("budget_usd = -5 refused when the router is built, Q set or not", "Q not set: " + without,
                   without.startswith("accepted") and with_key.startswith("ValueError"))


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
