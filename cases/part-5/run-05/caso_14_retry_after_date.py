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

# A 429 whose Retry-After is a date (the other form HTTP allows), 120 s ahead. How long does the key rest?
import time
from email.utils import formatdate
from llm_router.transports import OpenAICompatTransport

class StatusError(Exception):          # what an SDK raises: a status and the response with its headers
    def __init__(self, status, retry_after):
        super().__init__("HTTP %d" % status)
        self.status_code = status
        self.response = NS(headers={"retry-after": retry_after})

async def rest_of(header):
    clock, sent = Clock(), []

    async def create(**kw):
        sent.append(clock.t)
        raise StatusError(429, header)

    client = NS(chat=NS(completions=NS(create=create)))
    pool = KeyPool("p", [("K", "s")], clock=clock, sleep=clock.sleep)
    router = Router(models={"a": ModelSpec("a", "p", "a", 1.0, 10.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(10, None, clock)}, pools={"p": pool},
                    transports={"p": OpenAICompatTransport(client_factory=lambda key, url: client)}, clock=clock)
    for wait in (0, 60):               # one call now, one 60 s later: the provider asked for 120
        clock.t += wait
        try:
            await router.complete("r", MSG)
        except ChainExhausted:
            pass
        if wait == 0:
            rest = pool.credentials[0].cooldown_until - clock.t
    return rest, len(sent)

async def main():
    seconds = await rest_of("120")
    date = formatdate(time.time() + 120, usegmt=True)
    got = await rest_of(date)
    print("control, retry-after: 120            : the key rests %.0f s, calls sent in the first 60 s: %d" % seconds)
    print("expected with the date 120 s from now: about 120 s, 1 call")
    print("got                                  : the key rests %.0f s, calls sent in the first 60 s: %d" % got)
    return seconds == (120, 1) and (got[0] < 100 or got[1] != 1)

finish(asyncio.run(main()))
