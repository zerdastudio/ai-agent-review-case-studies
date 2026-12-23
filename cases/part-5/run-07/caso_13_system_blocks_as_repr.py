"""A system message written as text blocks reaches Anthropic as the Python repr of the list."""
import asyncio, sys, pathlib
from types import SimpleNamespace as NS
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import AnthropicTransport, KeyPool, ModelSpec, RoleBudget, Router

sent = {}
async def create(**kw):
    sent.update(kw)
    return NS(content=[NS(type="text", text="ok")], stop_reason="end_turn",
              usage={"input_tokens": 1, "output_tokens": 1})

def block(text):
    return [{"type": "text", "text": text}]

async def main() -> int:
    a = AnthropicTransport(client_factory=lambda key: NS(messages=NS(create=create)))
    router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1.0, output_per_m=1.0)},
                    chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0, None)},
                    pools={"p": KeyPool("p", [("k", "s")])}, transports={"p": a})
    await router.complete("r", [{"role": "system", "content": block("Answer in French.")},
                                {"role": "user", "content": block("Hello")}])
    print("expected: system is the text (or its blocks); the user's blocks pass as they are")
    print(f"got: user content = {sent['messages'][0]['content']!r}")
    print(f"got: system = {sent['system']!r}")
    return 0 if sent["system"] in ("Answer in French.", block("Answer in French.")) else 1

sys.exit(asyncio.run(main()))
