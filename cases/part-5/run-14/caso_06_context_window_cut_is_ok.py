import asyncio, sys
from types import SimpleNamespace as NS
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage
from llm_router.transports import AnthropicTransport

async def create(**kw):   # stand-in SDK client: the reply stopped because the context window filled up
    return NS(content=[NS(type="text", text="The three causes are: first, the")],
              stop_reason="model_context_window_exceeded", usage={"input_tokens": 10, "output_tokens": 8})

async def main():
    r = Router(models={"a": ModelSpec("a", "p", "m"), "b": ModelSpec("b", "q", "m")}, chains={"r": ["a", "b"]},
               budgets={"r": RoleBudget(1.0)},
               pools={"p": KeyPool("p", [("k", "s")]), "q": KeyPool("q", [("k2", "s2")])},
               transports={"p": AnthropicTransport(client_factory=lambda k: NS(messages=NS(create=create))),
                           "q": FakeTransport({"b": [Response("the whole answer.", Usage(1, 1))]})})
    res = await r.complete("r", [{"role": "user", "content": "x"}])
    print("expected: 'a' recorded as truncated, the next model tried, b's full answer returned")
    print(f"got: key={res.key} truncated={res.truncated} text={res.text!r} "
          f"attempts={[(a.key, a.outcome) for a in res.attempts]}")
    return 1 if res.key == "a" and not res.truncated else 0

sys.exit(asyncio.run(main()))
