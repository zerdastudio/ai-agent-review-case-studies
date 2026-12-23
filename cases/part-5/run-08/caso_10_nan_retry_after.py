import asyncio, os, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import ChainExhausted, KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router

sent = []
class RateLimited(Exception):
    status_code = 429
    response = NS(headers={"retry-after": "NaN"})

async def create(**kw):            # stand-in for the SDK client only
    sent.append(1)
    raise RateLimited()

async def main():
    client = NS(chat=NS(completions=NS(create=create)))
    t = OpenAICompatTransport(client_factory=lambda key, url: client)
    router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1, output_per_m=1)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(1.0)}, pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": t})
    for _ in range(2):
        try:
            await router.complete("r", [{"role": "user", "content": "hi"}])
        except ChainExhausted as e:
            last = [x.outcome for x in e.attempts]
    print("expected: the 429 rests the key, so the second request sends nothing")
    print(f"got: {len(sent)} calls sent; second request {last}")
    return len(sent) == 2

sys.exit(1 if asyncio.run(main()) else 0)
