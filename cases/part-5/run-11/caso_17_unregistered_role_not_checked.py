"""A role whose models have no key yet is dropped before its cap and window are checked."""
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
    def build(env, **bad):
        conf = {"providers": {"p": {"api_key_env": "K"}, "q": {"api_key_env": "Q"}},
                "models": {"a": {"provider": "p", "input_per_m": 1.0, "output_per_m": 1.0},
                           "b": {"provider": "q", "input_per_m": 1.0, "output_per_m": 1.0}},
                "roles": {"r": {"chain": ["a"], "budget_usd": 1.0}, "s": {"chain": ["b"], **bad}}}
        fake = FakeTransport({"a": [Response("A")]})
        try:
            return "built, warnings " + str(build_router(conf, env=env, transports={"p": fake, "q": fake}).warnings)
        except ValueError as e:
            return f"ValueError: {e}"
    got = {}
    for bad in ({"budget_usd": -5}, {}, {"budget_usd": 1.0, "window_hours": -1}):
        got[str(bad)] = (build({"K": "s"}, **bad), build({"K": "s", "Q": "t"}, **bad))
        print(f"role s with {bad}:\n   key of q missing: {got[str(bad)][0]}\n   key of q set:     {got[str(bad)][1]}")
    early = [a.startswith("ValueError") for a, _ in got.values()]
    return verdict("the three mistakes are refused with or without the key", f"refused without the key: {early}", all(early))


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
