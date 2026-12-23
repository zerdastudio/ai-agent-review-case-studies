import asyncio, os, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import (ChainExhausted, CircuitBreaker, KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router)

# a stand-in for the SDK client only: the reply OpenAI sends when its content filter withholds the answer
async def create(**kw):
    return NS(choices=[NS(message=NS(content=None, refusal=None), finish_reason="content_filter")],
              usage={"prompt_tokens": 10, "completion_tokens": 0, "total_tokens": 10})

async def main():
    client = NS(chat=NS(completions=NS(create=create)))
    t = OpenAICompatTransport(client_factory=lambda key, url: client)
    breaker = CircuitBreaker(3, 60)
    router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1, output_per_m=1)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(1.0)}, pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": t},
                    breaker=breaker)
    outcomes = []
    for _ in range(3):
        try:
            await router.complete("r", [{"role": "user", "content": "a filtered request"}])
        except ChainExhausted as e:
            outcomes += [x.outcome for x in e.attempts]
    print("expected: three refusals of the request; the breaker does not count them (model stays closed)")
    print("got:", outcomes, "-> breaker:", breaker.snapshot().get("a"))
    return breaker.peek("a") is None

sys.exit(1 if asyncio.run(main()) else 0)
