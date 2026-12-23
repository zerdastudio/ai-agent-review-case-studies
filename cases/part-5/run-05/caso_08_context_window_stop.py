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

# Anthropic stops with stop_reason "model_context_window_exceeded" when the text is cut by the context window.
from llm_router.transports import AnthropicTransport
async def main():
    async def create(**kw):
        return NS(content=[NS(type="text", text="The three causes are: first,")],
                  stop_reason="model_context_window_exceeded", usage={"input_tokens": 1000, "output_tokens": 100})

    client = NS(messages=NS(create=create))
    models = {"a": ModelSpec("a", "pa", "a", 1.0, 10.0), "b": ModelSpec("b", "pb", "b", 1.0, 10.0)}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10, None)},
                    pools={"pa": KeyPool("pa", [("K", "s")]), "pb": KeyPool("pb", [("K", "t")])},
                    transports={"pa": AnthropicTransport(client_factory=lambda key: client),
                                "pb": FakeTransport({"b": [Response("full answer", OK)]})})
    res = await router.complete("r", MSG)
    print("expected: a is 'truncated', b answers 'full answer'")
    print("got     :", [(x.key, x.outcome) for x in res.attempts], repr(res.text), "truncated =", res.truncated)
    return res.key == "a" and not res.truncated

finish(asyncio.run(main()))
