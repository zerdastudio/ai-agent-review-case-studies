"""load_router(clock=...) gives the clock to the router only: budgets, pools and breaker keep the real one."""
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
    rpm = 1
    max_wait = 0
    [models.a]
    provider = "p"
    input_per_m = 1.0
    output_per_m = 1.0
    [roles.r]
    chain = ["a"]
    budget_usd = 1.0
    window_hours = 1
    """)
    clock = Clock()
    router = load_router(path, env={"K": "s"}, transports={"p": FakeTransport({"a": [Response("A", reported_cost=0.5)]})},
                         clock=clock)
    asyncio.run(router.complete("r", MSG))
    clock.t += 7200                       # two hours on the clock that was given
    left = router.budgets["r"].resets_in()
    try:
        got = asyncio.run(router.complete("r", MSG)).key
    except RouterError as e:
        got = f"{type(e).__name__}: {e}"
    return verdict("two hours later: the 1 h window has ended (resets_in None) and the key has room, 'a' answers",
                   f"resets_in {left}, {got!r}", left is None and got == "a")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
