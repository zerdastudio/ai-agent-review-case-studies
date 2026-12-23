"""A Response whose Usage holds a None count makes complete() raise TypeError: no fallback, no ledger row."""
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
    clock = Clock()
    rows = []
    transport = FakeTransport({"a": [Response("hi", Usage(input=None, output=5))], "b": [ok("from b")]})
    router = build(transport, clock, ["a", "b"], on_attempt=rows.append)
    try:
        got = "answer from " + asyncio.run(router.complete("r", MSG)).key
        raised = False
    except TypeError as e:
        got, raised = f"TypeError: {e}", True
    return "an answer (from a or b) and a ledger row for the call to a", \
        f"{got}; calls sent {transport.calls}; ledger rows {[(a.key, a.outcome) for a in rows]}", raised and not rows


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
