import sys, os, asyncio
sys.path.insert(0, os.path.abspath("src"))
from types import SimpleNamespace as NS
from llm_router import Router, ModelSpec, KeyPool, RoleBudget, FakeTransport, Response
from llm_router.transports import AnthropicTransport

async def create(**kw):   # the answer is cut because the context window filled up
    return NS(content=[NS(type="text", text="The three steps are: first, ")],
              stop_reason="model_context_window_exceeded", usage={"input_tokens": 5, "output_tokens": 7})

async def main():
    t = AnthropicTransport(client_factory=lambda k: NS(messages=NS(create=create)))
    router = Router(models={"a": ModelSpec("a", "p1", "m", 1.0, 1.0), "b": ModelSpec("b", "p2", "n", 1.0, 1.0)},
                    chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10)},
                    pools={p: KeyPool(p, [(p, p)]) for p in ("p1", "p2")},
                    transports={"p1": t, "p2": FakeTransport({"b": [Response("The full answer.")]})})
    r = await router.complete("r", [{"role": "user", "content": "hi"}])
    print("expected: a text cut short moves on; 'b' answers")
    print(f"got: key={r.key} truncated={r.truncated} text={r.text!r} ledger={[a.outcome for a in r.attempts]}")
    return 1 if r.key == "a" and not r.truncated else 0

sys.exit(asyncio.run(main()))
