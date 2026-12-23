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

# Every count is null, only `cost` is there, and use_reported_cost is off: priced at zero. Is there a warning?
from llm_router.transports import OpenAICompatTransport
logging.disable(logging.NOTSET)
seen = []
class H(logging.Handler):
    def emit(self, record):
        seen.append(record.getMessage())
lg = logging.getLogger("llm_router"); lg.addHandler(H()); lg.propagate = False

async def one(usage):
    seen.clear()
    async def create(**kw):
        return NS(choices=[NS(message=NS(content="an answer", refusal=None), finish_reason="stop")], usage=usage)
    client = NS(chat=NS(completions=NS(create=create)))
    router = Router(models={"a": ModelSpec("a", "p", "a", 1.0, 10.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(10, None)}, pools={"p": KeyPool("p", [("K", "s")])},
                    transports={"p": OpenAICompatTransport(client_factory=lambda key, url: client)})
    res = await router.complete("r", MSG)
    return res.request_cost, list(seen)

nulls = {"prompt_tokens": None, "completion_tokens": None, "total_tokens": None}
control = asyncio.run(one(nulls))
got = asyncio.run(one({**nulls, "cost": 0.002}))
print("control, counts all null            : cost, warnings =", control)
print("expected with a `cost` beside them  : cost 0.0 and the same warning (no count, the cost is not taken)")
print("got                                 : cost, warnings =", got)
finish(got[0] == 0 and not got[1] and bool(control[1]))
