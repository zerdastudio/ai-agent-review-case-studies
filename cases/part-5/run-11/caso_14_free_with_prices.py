"""A model with free = true and prices is charged and capped, while the warning says it costs $0."""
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
    conf = {"providers": {"p": {"api_key_env": "K"}},
            "models": {"a": {"provider": "p", "free": True, "input_per_m": 1.0, "output_per_m": 10.0}},
            "roles": {"r": {"chain": ["a"], "budget_usd": 0.015}}}
    fake = FakeTransport({"a": [Response("A", Usage(input=1000, output=1000))]})
    try:
        router = build_router(conf, env={"K": "s"}, transports={"p": fake})
    except ValueError as e:
        return verdict("the contradiction is refused, or the calls cost $0", f"ValueError: {e}", True)
    said = [w for w in router.warnings if "free" in w]
    cost = asyncio.run(router.complete("r", MSG)).request_cost
    try:
        asyncio.run(router.complete("r", MSG))
        second = "answered"
    except BudgetExhausted as e:
        second = f"BudgetExhausted: {e}"
    return verdict("what the warning says (calls cost $0, the cap never limits them), or no such warning",
                   f"warning {said}; first call cost ${cost}; second: {second}", not said or (cost == 0 and second == "answered"))


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
