"""A call sent before the breaker opened, failing late, restarts the cooldown and takes the trial away."""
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
    asked = []
    async def go():
        gate = asyncio.Event()
        async def t(spec, key, messages, room):
            asked.append(spec.key)
            if spec.key == "b":
                return Response("from b", Usage(10, 0, 0, 10))
            if len(asked) == 1:
                await gate.wait()                    # the first call to a hangs
            if clock.t < 1060 or len(asked) == 1 or gate.is_set() and not healthy:
                raise TransportError("down", status=400)
            return Response("from a", Usage(10, 0, 0, 10))
        healthy = []
        r = router(t, ["a", "b"], clock)
        slow = asyncio.create_task(r.complete("r", MSG))
        await asyncio.sleep(0)
        for _ in range(3):
            await r.complete("r", MSG)               # three failures at 0 s: a opens for 60 s
        clock.t += 59
        gate.set()                                   # at 59 s the old call fails too
        await slow
        healthy.append(1)                            # a works again
        clock.t += 2                                 # 61 s after it opened
        return (await r.complete("r", MSG)).text
    got = asyncio.run(go())
    return verdict("'from a' (61 s after a opened, with a 60 s cooldown, a gets its trial)", got, got != "from a")


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
