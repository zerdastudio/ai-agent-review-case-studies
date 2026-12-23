"""A failure of a call sent before the breaker opened restarts the cooldown."""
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

    async def go():
        late = asyncio.Event()
        n = []

        async def transport(spec, key, messages, room):
            if spec.key == "b":
                return ok("from b")
            n.append(clock.t)
            if len(n) == 1:
                await late.wait()                    # the first call, still in flight when the breaker opens
                raise TransportError("slow failure", status=400)
            if len(n) <= 4:
                raise TransportError("bad", status=400)
            return ok("from a, healthy again")

        router = build(transport, clock, ["a", "b"])
        slow = asyncio.ensure_future(router.complete("r", MSG))
        await asyncio.sleep(0.01)
        for _ in range(3):
            await router.complete("r", MSG)          # three failures in a row: a opens at t=1000
        clock.t = 1055.0
        late.set()
        await slow                                   # the old call fails at t=1055
        clock.t = 1061.0                             # 61 s after a opened, cooldown 60 s
        return (await router.complete("r", MSG)).text

    got = asyncio.run(go())
    return "61 s after opening, a gets its trial: 'from a, healthy again'", repr(got), got == "from b"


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
