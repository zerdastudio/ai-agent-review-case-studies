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

# An endpoint that reports the thinking in completion_tokens_details AND outside completion_tokens (total says so).
async def main():
    u = {"prompt_tokens": 1000, "completion_tokens": 100, "total_tokens": 1400,
         "completion_tokens_details": {"reasoning_tokens": 300}}

    async def create(**kw):
        return NS(choices=[NS(message=NS(content="an answer", refusal=None), finish_reason="stop")], usage=u)

    client = NS(chat=NS(completions=NS(create=create)))
    router = Router(models={"a": ModelSpec("a", "p", "a", 1.0, 10.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(10, None)}, pools={"p": KeyPool("p", [("K", "s")])},
                    transports={"p": OpenAICompatTransport(client_factory=lambda key, url: client)})
    res = await router.complete("r", MSG)
    want = (1000 * 1.0 + 400 * 10.0) / 1e6
    print("the provider's block:", u)
    print("expected: 1400 tokens (visible 100, reasoning 300), cost $%.6f" % want)
    print("got     : %d tokens (visible %d, reasoning %d), cost $%.6f" % (
        res.usage.total, res.usage.output, res.usage.reasoning, res.request_cost))
    return res.usage.total != 1400

from llm_router.transports import OpenAICompatTransport
finish(asyncio.run(main()))
