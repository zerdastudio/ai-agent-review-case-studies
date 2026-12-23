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

# A request waits for a key of `m`; while it waits, `m`'s breaker opens. Is `m` still called?
async def main():
    clock = Clock()
    calls, waiting, go_on = [], asyncio.Event(), asyncio.Event()

    async def sleep(s):            # the wait for a key: held until the breaker has opened
        waiting.set()
        await go_on.wait()
        clock.t += s

    async def transport(spec, key, messages, room):
        calls.append(spec.key)
        if spec.key == "m":
            if len(calls) == 1:
                await waiting.wait()   # the first call fails while the second request waits for the key
            raise TransportError("bad", status=400)   # 400: the key does not rest
        return Response("B", OK)

    models = {k: ModelSpec(k, "p" + k, k, 1.0, 10.0) for k in ("m", "b")}
    pools = {"pm": KeyPool("pm", [("K", "s1")], rpm=6, max_wait=10, clock=clock, sleep=sleep),
             "pb": KeyPool("pb", [("K", "s2")], clock=clock, sleep=clock.sleep)}
    for _ in range(5):
        pools["pm"].credentials[0].take(1)         # one request left in the minute
    router = Router(models=models, chains={"r": ["m", "b"]}, budgets={"r": RoleBudget(10, None, clock)},
                    pools=pools, transports={"pm": transport, "pb": transport},
                    breaker=CircuitBreaker(1, 60, clock), clock=clock)
    first = asyncio.create_task(router.complete("r", MSG))
    second = asyncio.create_task(router.complete("r", MSG))
    await first
    verdict = router.breaker.peek("m")
    go_on.set()
    res = await second
    print("breaker of m when the second request gets its key:", "open" if verdict is None else verdict)
    outcomes = [(a.key, a.outcome) for a in res.attempts]
    print("expected: the second request skips m: [('b', 'ok')]")
    print("got     :", outcomes, "- calls sent to m:", calls.count("m"))
    return verdict is None and outcomes[0][0] == "m"

finish(asyncio.run(main()))
