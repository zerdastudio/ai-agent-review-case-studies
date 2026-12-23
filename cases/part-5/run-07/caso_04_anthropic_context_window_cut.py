"""An Anthropic reply cut short by the context window is returned as a complete answer."""
import asyncio, sys, pathlib
from types import SimpleNamespace as NS
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import (AnthropicTransport, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def create(**kw):
    return NS(content=[NS(type="text", text="The first half of the")], stop_reason="model_context_window_exceeded",
              usage={"input_tokens": 100, "output_tokens": 5})

async def main() -> int:
    models = {k: ModelSpec(k, k, k, input_per_m=1.0, output_per_m=1.0) for k in ("a", "b")}
    a = AnthropicTransport(client_factory=lambda key: NS(messages=NS(create=create)))
    b = FakeTransport({"b": [Response("The whole answer.", Usage(input=1, output=1))]})
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0, None)},
                    pools={k: KeyPool(k, [(k, "s-" + k)]) for k in models}, transports={"a": a, "b": b})
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    print("expected: a's text is cut short, so the chain moves on to b")
    print(f"got: key={res.key} truncated={res.truncated} text={res.text!r} "
          f"attempts={[(x.key, x.outcome) for x in res.attempts]}")
    return 1 if res.key == "a" and not res.truncated else 0

sys.exit(asyncio.run(main()))
