"""An OpenAI-compatible content-filter stop (a refusal about the request) counts against the model's breaker."""
import asyncio, sys, pathlib
from types import SimpleNamespace as NS
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import (FakeTransport, KeyPool, ModelSpec, OpenAICompatTransport, Response, RoleBudget, Router, Usage)

async def create(**kw):   # what the SDK returns when the provider's content filter blocks a reply
    return NS(choices=[NS(message=NS(content=None, refusal=None), finish_reason="content_filter")],
              usage={"prompt_tokens": 10, "completion_tokens": 0, "total_tokens": 10})

async def main() -> int:
    models = {k: ModelSpec(k, k, k, input_per_m=1.0, output_per_m=1.0) for k in ("a", "b")}
    a = OpenAICompatTransport(client_factory=lambda key, url: NS(chat=NS(completions=NS(create=create))))
    b = FakeTransport({"b": [Response("B", Usage(input=1, output=1))]})
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0, None)},
                    pools={k: KeyPool(k, [(k, "s-" + k)]) for k in models}, transports={"a": a, "b": b})
    for _ in range(3):
        res = await router.complete("r", [{"role": "user", "content": "blocked request"}])
        print("attempts:", [(x.key, x.outcome) for x in res.attempts])
    print("expected: a filtered reply is a refusal; model a's breaker stays closed")
    print("got: breaker", router.breaker.snapshot(), "| a admitted:", router.breaker.peek("a"))
    return 1 if router.breaker.peek("a") is None else 0

sys.exit(asyncio.run(main()))
