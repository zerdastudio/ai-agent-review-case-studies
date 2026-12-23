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

# A system message whose content is a list of text blocks (a form the API takes, for system and user alike).
from llm_router.transports import AnthropicTransport
async def main():
    sent = {}

    async def create(**kw):
        sent.update(kw)
        return NS(content=[NS(type="text", text="ok")], stop_reason="end_turn",
                  usage={"input_tokens": 10, "output_tokens": 1})

    router = Router(models={"a": ModelSpec("a", "p", "a", 1.0, 10.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(10, None)}, pools={"p": KeyPool("p", [("K", "s")])},
                    transports={"p": AnthropicTransport(client_factory=lambda key: NS(messages=NS(create=create)))})
    system = [{"type": "text", "text": "Answer in one word."}]
    user = [{"type": "text", "text": "hello"}]
    await router.complete("r", [{"role": "system", "content": system}, {"role": "user", "content": user}])
    print("user content sent, untouched:", sent["messages"][0]["content"] == user)
    print("expected system: %r or the blocks themselves" % system[0]["text"])
    print("got      system: %r (a %s)" % (sent["system"], type(sent["system"]).__name__))
    return sent["system"] not in (system, system[0]["text"])

finish(asyncio.run(main()))
