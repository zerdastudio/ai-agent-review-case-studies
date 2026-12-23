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

# A mistake in a role whose provider has no key yet: does it show now, or on the day the key is set?
path = os.path.join(TMP, "router.toml")
with open(path, "w") as f:
    f.write('''
[providers.one]
api_key_env = "KEY_ONE"
[providers.two]
api_key_env = "KEY_TWO"
[models.a]
provider = "one"
input_per_m = 1.0
output_per_m = 1.0
[models.b]
provider = "two"
input_per_m = 1.0
output_per_m = 1.0
[roles.good]
chain = ["a"]
budget_usd = 1.0
[roles.bad]
chain = ["b"]
budget_usd = -5.0
''')

def attempt(env):
    try:
        r = load_router(path, env=env)
        return "loaded; warnings: %r" % r.warnings
    except ValueError as e:
        return "ValueError: %s" % e

with_key = attempt({"KEY_ONE": "k1", "KEY_TWO": "k2"})
without = attempt({"KEY_ONE": "k1"})
print("with KEY_TWO set     :", with_key)
print("expected without it  : the same ValueError")
print("got without it       :", without)
finish(with_key.startswith("ValueError") and not without.startswith("ValueError"))
