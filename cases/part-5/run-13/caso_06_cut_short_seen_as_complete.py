"""Anthropic's stop_reason 'model_context_window_exceeded' (text cut short) is returned as a complete answer."""
import asyncio, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
from llm_router import AnthropicTransport, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage

async def create(**kw):
    return NS(content=[NS(type="text", text="The first half of the")], stop_reason="model_context_window_exceeded",
              usage={"input_tokens": 100, "output_tokens": 5})

async def main():
    transports = {"pa": AnthropicTransport(client_factory=lambda k: NS(messages=NS(create=create))),
                  "pb": FakeTransport({"b": [Response("The whole answer.", Usage(1, output=3))]})}
    router = Router(models={k: ModelSpec(k, "p" + k, k, 1.0, 1.0) for k in ("a", "b")}, chains={"r": ["a", "b"]},
                    budgets={"r": RoleBudget(10)}, pools={p: KeyPool(p, [("K", p)]) for p in transports},
                    transports=transports)
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    print("expected: a's text is cut short, so b is tried and 'The whole answer.' is returned")
    print(f"got: {res.key!r} {res.text!r} truncated={res.truncated}", [(x.key, x.outcome) for x in res.attempts])
    return 1 if res.key == "a" and not res.truncated else 0

sys.exit(asyncio.run(main()))
