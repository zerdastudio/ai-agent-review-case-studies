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

# The provider's filter refuses three requests (finish_reason "content_filter", no text). Is the model kept in use?
from llm_router.transports import OpenAICompatTransport
async def main():
    replies = [("", "content_filter")] * 3 + [("A", "stop")]

    async def create(**kw):
        text, why = replies.pop(0)
        return NS(choices=[NS(message=NS(content=text, refusal=None), finish_reason=why)],
                  usage={"prompt_tokens": 10, "completion_tokens": 1})

    client = NS(chat=NS(completions=NS(create=create)))
    models = {k: ModelSpec(k, "p" + k, k, 1.0, 10.0) for k in ("a", "b")}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10, None)},
                    pools={"p" + k: KeyPool("p" + k, [("K", k)]) for k in ("a", "b")},
                    transports={"pa": OpenAICompatTransport(client_factory=lambda key, url: client),
                                "pb": FakeTransport({"b": [Response("B", OK)]})})
    first = [(await router.complete("r", MSG)).attempts[0].outcome for _ in range(3)]
    res = await router.complete("r", MSG)          # a harmless request, which a would answer
    print("expected: three 'refused', then the fourth request is answered by a")
    print("got     :", first, "then answered by", res.key, "- breaker:", router.breaker.snapshot())
    return res.key != "a"

finish(asyncio.run(main()))
