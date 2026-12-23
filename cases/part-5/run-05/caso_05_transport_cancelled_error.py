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

# A transport whose own inner task was cancelled raises CancelledError; nobody cancelled the request.
async def main():
    async def transport(spec, key, messages, room):
        if spec.key == "a":
            inner = asyncio.ensure_future(asyncio.sleep(5))   # e.g. a shared connection task, closed elsewhere
            asyncio.get_running_loop().call_soon(inner.cancel)
            await inner
        return Response("B", OK)

    models = {k: ModelSpec(k, "p", k, 1.0, 10.0) for k in ("a", "b")}
    seen = []
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10, None)},
                    pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": transport}, on_attempt=seen.append)
    print("expected: a counts as failed, b answers 'B'")
    try:
        res = await router.complete("r", MSG)
        print("got     :", res.text)
        return False
    except asyncio.CancelledError:
        asked = asyncio.current_task().cancelling()
        print("got     : complete() raised CancelledError; cancellations asked of the request:", asked,
              "- ledger:", [(a.key, a.outcome) for a in seen], "- breaker:", router.breaker.snapshot())
        return asked == 0

finish(asyncio.run(main()))
