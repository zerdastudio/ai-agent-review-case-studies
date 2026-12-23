"""Once a role is a little past its cap, a model declared free is refused too."""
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
    import logging
    logs = []
    handler = logging.Handler()
    handler.emit = lambda rec: logs.append(rec.getMessage())
    log = logging.getLogger("llm_router")
    log.addHandler(handler)
    log.propagate = False
    from llm_router import build_router
    conf = {"providers": {"p": {"api_key_env": "K"}},
            "models": {"local": {"provider": "p", "free": True},
                       "paid": {"provider": "p", "input_per_m": 1.0, "output_per_m": 10.0}},
            "roles": {"r": {"chain": ["local", "paid"], "budget_usd": 0.0105}}}
    transport = FakeTransport({
        "local": [TransportError("busy", status=400), ok("from the free model")],
        "paid": [Response("from paid", Usage(input=100, output=100), reported_cost=0.0115)]})   # above the table
    router = build_router(conf, env={"K": "secret"}, transports={"p": transport})

    async def go():
        await router.complete("r", MSG)              # local fails, paid answers and goes past the cap
        try:
            return (await router.complete("r", MSG)).text, None
        except BudgetExhausted as e:
            return f"BudgetExhausted: {e}", e.needed

    got, needed = asyncio.run(go())
    return f"'from the free model', as the warning says: {router.warnings}", got, needed == 0.0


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
