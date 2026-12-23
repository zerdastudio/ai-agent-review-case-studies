"""A model declared free is refused by a cap that, the router says, never limits it."""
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
    conf = {"providers": {"cloud": {"api_key_env": "C"}, "local": {"api_key_env": "L"}},
            "models": {"paid": {"provider": "cloud", "input_per_m": 1.0, "output_per_m": 10.0,
                                "max_output_tokens": 1000},
                       "own": {"provider": "local", "free": True}},
            "roles": {"r": {"premium": ["paid"], "standard": ["own"], "budget_usd": 0.0102}}}
    # paid's worst case is $0.010017 and fits; it bills 1000 input tokens, more than estimated: $0.0110, over the cap
    t = FakeTransport({"paid": [Response("paid answer", Usage(input=1000, output=1000))],
                       "own": [Response("free answer", Usage(input=1000, output=1000))]})
    r = build_router(conf, env={"C": "x", "L": "y"}, transports={"cloud": t, "local": t})
    print("the router says:", [w for w in r.warnings if "free" in w])
    asyncio.run(r.complete("r", MSG, grade="premium"))
    try:
        got = asyncio.run(r.complete("r", MSG, grade="standard")).text
    except BudgetExhausted as e:
        got = f"BudgetExhausted: {e}"
    return verdict("'free answer' (the call costs $0: the cap does not limit it)", got, got != "free answer")


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
