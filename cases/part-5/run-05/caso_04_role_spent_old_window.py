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

# `a` is cut short and charged; then `b` fails after the window has ended. role_spent = spending in the CURRENT window?
async def main():
    clock = Clock()

    async def transport(spec, key, messages, room):
        if spec.key == "a":
            return Response("half", OK, finish="length")
        clock.t += 30
        raise TransportError("down", status=400)

    models = {k: ModelSpec(k, "p", k, 1.0, 10.0) for k in ("a", "b")}
    budget = RoleBudget(10, 20, clock)
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": budget},
                    pools={"p": KeyPool("p", [("K", "s")], clock=clock, sleep=clock.sleep)},
                    transports={"p": transport}, clock=clock)
    res = await router.complete("r", MSG)
    budget.is_open()                      # any reading that looks at the clock
    print("expected role_spent (spending of the current window):", budget.spent)
    print("got      role_spent:", res.role_spent)
    return res.role_spent != budget.spent

finish(asyncio.run(main()))
