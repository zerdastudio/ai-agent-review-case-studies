"""load_router(clock=...) leaves budgets, breaker and pools on the real clock."""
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
    clock = Clock()
    conf = {"providers": {"p": {"api_key_env": "P"}},
            "models": {"a": {"provider": "p", "input_per_m": 0, "output_per_m": 1000, "max_output_tokens": 1000}},
            "roles": {"r": {"chain": ["a"], "budget_usd": 1.0, "window_hours": 1}}}
    t = FakeTransport({"a": [Response("fine", Usage(0, 0, 0, 1000))]})
    r = build_router(conf, env={"P": "x"}, transports={"p": t}, clock=clock)
    asyncio.run(r.complete("r", MSG))                # $1.00: the cap is full
    clock.t += 7200                                  # two hours later, the 1 h window is over
    try:
        got = asyncio.run(r.complete("r", MSG)).text
    except BudgetExhausted as e:
        got = f"BudgetExhausted: {e}"
    return verdict("'fine' (the clock passed in says the window ended an hour ago)", got, got != "fine")


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
