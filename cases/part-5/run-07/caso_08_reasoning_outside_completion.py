"""Thinking reported in details and on top of completion_tokens: the visible output is dropped and not charged."""
import asyncio, sys, pathlib
from types import SimpleNamespace as NS
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router

usage = {"prompt_tokens": 10, "completion_tokens": 100, "total_tokens": 610,
         "completion_tokens_details": {"reasoning_tokens": 500}}   # 10 + 100 + 500 = 610

async def create(**kw):
    return NS(choices=[NS(message=NS(content="visible answer", refusal=None), finish_reason="stop")], usage=usage)

async def main() -> int:
    a = OpenAICompatTransport(client_factory=lambda key, url: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1.0, output_per_m=10.0)},
                    chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0, None)},
                    pools={"p": KeyPool("p", [("k", "s")])}, transports={"p": a})
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    want = (10 * 1.0 + 600 * 10.0) / 1e6
    print(f"expected: 610 tokens, output 100 + reasoning 500, cost ${want:.6f}")
    print(f"got: {res.usage.total} tokens, {res.usage}, cost ${res.request_cost:.6f}")
    return 1 if res.usage.total != 610 else 0

sys.exit(asyncio.run(main()))
