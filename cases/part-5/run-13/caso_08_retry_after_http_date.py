"""A retry-after sent as an HTTP date is ignored: the key is used again long before the provider allows it."""
import asyncio, sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from email.utils import formatdate
from types import SimpleNamespace as NS
from llm_router import ChainExhausted, KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router

class Status429(Exception):   # the shape of the SDK's error: status_code and response.headers
    status_code = 429
    def __init__(self):
        self.response = NS(headers={"retry-after": formatdate(time.time() + 3600, usegmt=True)})

calls = []
async def create(**kw):
    calls.append(1)
    raise Status429()

async def main():
    now = [0.0]
    transport = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "m", 1.0, 1.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(1)}, pools={"p": KeyPool("p", [("K", "s")], clock=lambda: now[0])},
                    transports={"p": transport})
    for t in (0.0, 60.0):   # the second request comes a minute later; the provider said to wait an hour
        now[0] = t
        try:
            await router.complete("r", [{"role": "user", "content": "hi"}])
        except ChainExhausted as e:
            print(f"t={t:.0f}s:", [x.outcome for x in e.attempts])
    print("expected: 1 call to the provider (retry-after: a date one hour ahead)")
    print(f"got: {len(calls)} calls")
    return 0 if len(calls) == 1 else 1

sys.exit(asyncio.run(main()))
