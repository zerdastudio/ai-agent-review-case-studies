import asyncio, sys, time
from email.utils import formatdate
from types import SimpleNamespace as NS
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import KeyPool, ModelSpec, Response, RoleBudget, Router, Usage, FakeTransport
from llm_router.transports import AnthropicTransport

calls = []
class RateLimited(Exception):
    status_code = 429
    def __init__(self):
        self.response = NS(headers={"retry-after": formatdate(time.time() + 600, usegmt=True)})

async def create(**kw):   # stand-in SDK client: 429 with an HTTP-date retry-after, 10 minutes ahead
    calls.append(1)
    raise RateLimited()

async def main():
    now = [1000.0]
    clock = lambda: now[0]
    r = Router(models={"a": ModelSpec("a", "p", "m"), "b": ModelSpec("b", "q", "m")}, chains={"r": ["a", "b"]},
               budgets={"r": RoleBudget(1.0)},
               pools={"p": KeyPool("p", [("k", "s")], clock=clock), "q": KeyPool("q", [("k2", "s2")], clock=clock)},
               transports={"p": AnthropicTransport(client_factory=lambda k: NS(messages=NS(create=create))),
                           "q": FakeTransport({"b": [Response("ok", Usage(1, 1))]})}, clock=clock)
    msg = [{"role": "user", "content": "x"}]
    await r.complete("r", msg)
    now[0] += 60   # one minute later: the provider asked for ten
    res = await r.complete("r", msg)
    print("expected: the key still rests (retry-after = 10 minutes), 1 call to the limited provider")
    print(f"got: {len(calls)} calls; second request: {[(a.key, a.outcome) for a in res.attempts]}")
    return 1 if len(calls) > 1 else 0

sys.exit(asyncio.run(main()))
