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

# Injected clock and sleep, rpm = 7: the refill comes up short by a rounding, and the wait left cannot move the clock.
class Stuck(Exception):
    pass

async def main():
    clock = Clock(1000.0)
    sleeps = []

    async def sleep(s):
        before = clock.t
        clock.t += s
        sleeps.append((s, clock.t != before))
        if len(sleeps) > 1000:
            raise Stuck

    pool = KeyPool("p", [("K", "s")], rpm=7, max_wait=100, clock=clock, sleep=sleep)
    print("expected: every acquire gets a key after one wait of at most 60/7 s (max_wait is 100)")
    for n in range(1, 28):
        sleeps.clear()
        try:
            await pool.acquire(1)
        except Stuck:
            print("got     : acquire number %d still looping after %d sleeps of %.1e s; the clock stands still: %s"
                  % (n, len(sleeps), sleeps[-1][0], not sleeps[-1][1]))
            return True
    print("got     : 27 keys")
    return False

finish(asyncio.run(main()))
