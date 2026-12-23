"""A model declared free keeps its prices: it is charged and the cap refuses it, against its warning."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
from llm_router import *
from llm_router import KeyPool, RoleBudget, CircuitBreaker

MSG = [{"role": "user", "content": "hello"}]


class Clock:
    t = 1000.0
    def __call__(self):
        return self.t
    async def sleep(self, s):
        self.t += s


def build(transport, clock, chain, **kw):
    """One provider and one key per model, everything on the same hand-moved clock."""
    limits = kw.pop("limits", {})
    window = kw.pop("window", 3600)
    sleep = kw.pop("sleep", clock.sleep)
    max_wait = kw.pop("max_wait", 10.0)
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(1.0, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=sleep, max_wait=max_wait,
                                           **limits.get(k, {})) for k in chain},
                  transports={"p-" + k: transport for k in chain},
                  breaker=CircuitBreaker(3, 60, clock=clock), clock=clock, **kw)


def ok(text="fine", **kw):
    return Response(text, Usage(input=1000, output=100), **kw)


def main(folder):
    from llm_router import build_router
    conf = {"providers": {"p": {"api_key_env": "K"}},
            "models": {"a": {"provider": "p", "free": True, "input_per_m": 1.0, "output_per_m": 10.0}},
            "roles": {"r": {"chain": ["a"], "budget_usd": 0.012}}}
    router = build_router(conf, env={"K": "secret"}, transports={"p": FakeTransport({"a": [ok()]})})

    async def go():
        cost = (await router.complete("r", MSG)).request_cost
        try:
            await router.complete("r", MSG)
            return cost, "second call served"
        except BudgetExhausted as e:
            return cost, f"BudgetExhausted: {e}"

    cost, second = asyncio.run(go())
    return f"as the warning says: {router.warnings}", f"first call cost ${cost:.6f}; {second}", cost > 0


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        expected, got, defect = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    sys.exit(1 if defect else 0)
