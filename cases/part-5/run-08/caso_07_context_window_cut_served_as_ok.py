import asyncio, os, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import (AnthropicTransport, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

# a stand-in for the SDK client only: the reply was cut because the model's context window filled up
async def create(**kw):
    return NS(content=[NS(type="text", text="The three causes are: first,")],
              stop_reason="model_context_window_exceeded", usage={"input_tokens": 10, "output_tokens": 8})

async def main():
    a = AnthropicTransport(client_factory=lambda key: NS(messages=NS(create=create)))
    b = FakeTransport({"b": [Response("The three causes are: x, y and z.", Usage(1, 1))]})
    models = {k: ModelSpec(k, "p-" + k, k, input_per_m=1, output_per_m=1) for k in "ab"}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0)},
                    pools={"p-" + k: KeyPool("p-" + k, [(k, "s" + k)]) for k in "ab"},
                    transports={"p-a": a, "p-b": b})
    res = await router.complete("r", [{"role": "user", "content": "why?"}])
    outcomes = [(x.key, x.outcome) for x in res.attempts]
    print("expected: a is recorded as truncated and b, with the whole text, answers")
    print(f"got: {outcomes}; served {res.key} truncated={res.truncated} text={res.text!r}")
    return res.key == "a" and not res.truncated

sys.exit(1 if asyncio.run(main()) else 0)
