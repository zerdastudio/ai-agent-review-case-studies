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

# A transport of one's own returns a Response whose Usage has a null count: a paid answer. What does the router do?
async def main():
    models = {k: ModelSpec(k, "p", k, 1.0, 10.0) for k in ("a", "b")}
    fake = FakeTransport({"a": [Response("A", Usage(input=None, output=100))], "b": [Response("B", OK)]})
    seen = []
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10, None)},
                    pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": fake}, on_attempt=seen.append)
    print("expected: one ledger row for each call made, and an answer or a RouterError")
    try:
        got = (await router.complete("r", MSG)).text
    except Exception as e:
        got = "%s: %s" % (type(e).__name__, e)
    print("got     :", got, "- calls made:", len(fake.calls), "- ledger rows:", len(seen))
    return len(seen) != len(fake.calls)

finish(asyncio.run(main()))
