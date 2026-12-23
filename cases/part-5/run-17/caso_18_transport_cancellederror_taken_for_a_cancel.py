"""A CancelledError raised inside a transport is recorded as a cancelled request and ends it, with no fallback."""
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

    async def transport(spec, key, messages, room):
        if spec.key == "a":
            inner = asyncio.ensure_future(asyncio.sleep(60))   # a task of the transport's own, which it cancels
            await asyncio.sleep(0)
            inner.cancel()
            await inner
        return ok("from b")

    router = build(transport, clock, ["a", "b"], on_attempt=rows.append)

    async def go():
        try:
            return (await router.complete("r", MSG)).text, asyncio.current_task().cancelling()
        except asyncio.CancelledError:
            return "CancelledError out of complete()", asyncio.current_task().cancelling()

    got, asked = asyncio.run(go())
    seen = [(a.key, a.outcome, a.error) for a in rows]
    return "'from b', with a's attempt recorded as an error (nobody cancelled the request)", \
        f"{got}; cancellations asked of the caller's task: {asked}; ledger {seen}", \
        asked == 0 and rows[0].outcome == "cancelled" and got != "from b"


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
