import asyncio, sys
from types import SimpleNamespace as NS
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import KeyPool, ModelSpec, RoleBudget, Router
from llm_router.transports import AnthropicTransport

sent = {}
async def create(**kw):   # stand-in SDK client: keeps what would have gone to the API
    sent.update(kw)
    return NS(content=[NS(type="text", text="ok")], stop_reason="end_turn",
              usage={"input_tokens": 1, "output_tokens": 1})

async def main():
    r = Router(models={"a": ModelSpec("a", "p", "m")}, chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0)},
               pools={"p": KeyPool("p", [("k", "s")])},
               transports={"p": AnthropicTransport(client_factory=lambda k: NS(messages=NS(create=create)))})
    blocks = [{"type": "text", "text": "Answer in French."}]   # text content written as blocks
    await r.complete("r", [{"role": "system", "content": blocks}, {"role": "user", "content": blocks}])
    print("expected: system = 'Answer in French.' (or the same blocks), as the user message keeps its blocks")
    print(f"got: system = {sent['system']!r}")
    print(f"     user content = {sent['messages'][0]['content']!r}")
    return 0 if sent["system"] in ("Answer in French.", blocks) else 1

sys.exit(asyncio.run(main()))
