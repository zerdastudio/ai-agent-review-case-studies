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

# `b` is open when the request starts, and its cooldown ends while the request is on `a`. `a` fails: is `b` tried?
async def main():
    clock = Clock()
    calls = []

    async def transport(spec, key, messages, room):
        calls.append(spec.key)
        if spec.key == "a":
            clock.t += 20
            raise TransportError("down", status=400)
        return Response("B", OK)

    models = {k: ModelSpec(k, "p", k, 1.0, 10.0) for k in ("a", "b")}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10, None, clock)},
                    pools={"p": KeyPool("p", [("K", "s")], clock=clock, sleep=clock.sleep)},
                    transports={"p": transport}, breaker=CircuitBreaker(1, 60, clock), clock=clock)
    router.breaker.failure("b")
    clock.t += 50                                  # 10 s of cooldown left; the call to a takes 20
    print("expected: a fails, b (cooldown over, trial free) answers 'B'")
    try:
        res = await router.complete("r", MSG)
        print("got     :", res.text)
        return False
    except ChainExhausted as e:
        verdict = router.breaker.peek("b")
        print("got     :", e, "- the breaker's verdict on b now:", verdict, "- calls:", calls)
        return verdict is not None

finish(asyncio.run(main()))
