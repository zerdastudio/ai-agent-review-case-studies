import sys, os, asyncio
sys.path.insert(0, os.path.abspath("src"))
from types import SimpleNamespace as NS
from llm_router import Router, ModelSpec, KeyPool, RoleBudget, ChainExhausted
from llm_router.transports import OpenAICompatTransport

async def create(**kw):   # the provider's filter blocks this request: finish_reason "content_filter", no text
    return NS(choices=[NS(message=NS(content=None, refusal=None), finish_reason="content_filter")],
              usage={"prompt_tokens": 5, "completion_tokens": 0, "total_tokens": 5})

async def main():
    t = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "m", 1.0, 1.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(10)}, pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": t})
    for _ in range(3):
        try: await router.complete("r", [{"role": "user", "content": "blocked prompt"}])
        except ChainExhausted as e: print([a.outcome for a in e.attempts])
    state = router.breaker.snapshot()
    print("expected: a filtered request is a refusal and does not count against the model")
    print("got: breaker =", state)
    return 1 if state.get("a", {}).get("open") else 0

sys.exit(asyncio.run(main()))
