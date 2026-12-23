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

# load_router(path, clock=...) hands the clock to the Router only: does the budget window follow it?
path = os.path.join(TMP, "router.toml")
with open(path, "w") as f:
    f.write('''
[providers.one]
api_key_env = "KEY_ONE"
[models.a]
provider = "one"
input_per_m = 1.0
output_per_m = 10.0
[roles.r]
chain = ["a"]
budget_usd = 0.011
window_hours = 1
''')
async def main():
    clock = Clock()
    router = load_router(path, env={"KEY_ONE": "k"}, clock=clock,
                         transports={"one": FakeTransport({"a": [Response("A", OK)]})})
    await router.complete("r", MSG)
    clock.t += 2 * 3600                   # the one-hour window is over on the clock given
    print("expected: two hours later on the clock given, the role answers again")
    try:
        res = await router.complete("r", MSG)
        print("got     :", res.text)
        return False
    except BudgetExhausted as e:
        print("got     :", e)
        return True

finish(asyncio.run(main()))
