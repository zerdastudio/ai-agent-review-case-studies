import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from types import SimpleNamespace as NS
from llm_router import *
from llm_router import (CircuitBreaker, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router,
                        TransportError, Usage)

MSG = [{"role": "user", "content": "hello"}]
OK = Usage(input=1000, output=100)


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    async def sleep(self, s):
        self.t += s


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)


TMP = tempfile.mkdtemp()

# Four calls to `a` start together. Three fail at once and open the breaker (60 s). The fourth, sent BEFORE it opened,
# fails 59 s later. `a` works again from then on. Does it get its trial when the 60 s are over?
async def serve(late):
    clock, slow_end, together = Clock(), asyncio.Event(), asyncio.Event()
    n, broken = [0], [True]

    async def a(spec, key, messages, room):
        n[0] += 1
        mine = n[0]
        if mine <= 4:                                    # the first four are in flight together
            if mine == 4:
                together.set()
            await together.wait()
        if mine == 4 and late:
            await slow_end.wait()
        if broken[0]:
            raise TransportError("down", status=400)      # 400: the key does not rest
        return Response("A", OK)

    models = {k: ModelSpec(k, "p" + k, k, 1.0, 10.0) for k in ("a", "b")}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10, None, clock)},
                    pools={"p" + k: KeyPool("p" + k, [("K", k)], clock=clock, sleep=clock.sleep) for k in models},
                    transports={"pa": a, "pb": FakeTransport({"b": [Response("B", OK)]})},
                    breaker=CircuitBreaker(3, 60, clock), clock=clock)
    tasks = [asyncio.create_task(router.complete("r", MSG)) for _ in range(4)]
    await asyncio.gather(*tasks[:3])
    in_flight = n[0] == 4
    opened = in_flight and router.breaker.peek("a") is None
    clock.t += 59
    slow_end.set()
    await tasks[3]
    broken[0] = False
    clock.t += 2                                          # 61 s after the breaker opened
    first = (await router.complete("r", MSG)).key
    clock.t += 57                                         # 118 s after it opened
    second = (await router.complete("r", MSG)).key
    return opened, first, second

async def main():
    control, got = await serve(False), await serve(True)
    print("(breaker open at t=0, model that answers at t=61, at t=118; `a` is healthy at both)")
    print("control, all four fail at t=0   :", control)
    print("expected, the fourth ends at 59 :", (True, "a", "a"))
    print("got                             :", got)
    return control == (True, "a", "a") and got[0] and got[1:] != ("a", "a")

finish(asyncio.run(main()))
