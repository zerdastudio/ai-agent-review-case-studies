"""A model declared free is refused by the cap once the role has spent past it."""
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
    path = os.path.join(tmp, "r.toml")
    with open(path, "w") as f:
        f.write("""
    [providers.p]
    api_key_env = "K"
    [models.paid]
    provider = "p"
    input_per_m = 1.0
    output_per_m = 1.0
    [models.free]
    provider = "p"
    free = true
    [roles.r]
    chain = ["paid", "free"]
    budget_usd = 0.01
    """)
    fake = FakeTransport({"paid": [Response("", finish="refusal", reported_cost=0.02)], "free": [Response("FREE")]})
    router = load_router(path, env={"K": "s"}, transports={"p": fake})
    print("warnings:", router.warnings)
    try:
        got = asyncio.run(router.complete("r", MSG)).key
    except BudgetExhausted as e:
        got = f"BudgetExhausted: {e}"
    return verdict("paid refuses (and cost $0.02, past the $0.01 cap); the free model, which the cap never limits, answers",
                   f"{got!r}; calls {[c[0] for c in fake.calls]}", got == "free")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
