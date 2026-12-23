"""A Retry-After given as an HTTP date is ignored: the key is used again long before the provider allows."""
import asyncio, sys, pathlib
from email.utils import formatdate
import time
from types import SimpleNamespace as NS
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import ChainExhausted, KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router

class RateLimitError(Exception):
    status_code = 429
    def __init__(self):
        self.response = NS(headers={"retry-after": formatdate(time.time() + 3600, usegmt=True)})

calls = []
async def create(**kw):
    calls.append(1)
    raise RateLimitError()

async def main() -> int:
    now = [1000.0]
    clock = lambda: now[0]
    a = OpenAICompatTransport(client_factory=lambda key, url: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1.0, output_per_m=1.0)},
                    chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0, None, clock=clock)},
                    pools={"p": KeyPool("p", [("k", "s")], clock=clock)}, transports={"p": a}, clock=clock)
    for wait in (0, 31):
        now[0] += wait
        try:
            await router.complete("r", [{"role": "user", "content": "hi"}])
        except ChainExhausted as e:
            print(f"t+{wait}s:", [x.outcome for x in e.attempts])
    print("expected: retry-after is one hour ahead, so 31 s later the key still rests (1 call sent)")
    print(f"got: {len(calls)} calls sent")
    return 1 if len(calls) > 1 else 0

sys.exit(asyncio.run(main()))
