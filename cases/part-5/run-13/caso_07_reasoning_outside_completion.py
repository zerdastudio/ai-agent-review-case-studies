"""completion_tokens without the thinking, reasoning_tokens in the details, total with both: output is not billed."""
import asyncio, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
from llm_router import KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router

async def create(**kw):   # reasoning outside completion_tokens (as xAI reports it): 100 in, 500 visible, 300 thinking, total 900
    usage = {"prompt_tokens": 100, "completion_tokens": 500, "total_tokens": 900,
             "completion_tokens_details": {"reasoning_tokens": 300}}
    return NS(choices=[NS(message=NS(content="answer", refusal=None), finish_reason="stop")], usage=usage)

async def main():
    transport = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "m", 1.0, 10.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(1)}, pools={"p": KeyPool("p", [("K", "s")])},
                    transports={"p": transport})
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    want = (100 * 1.0 + 800 * 10.0) / 1e6
    print(f"expected: 800 output tokens billed (total - prompt), cost ${want:.6f}")
    print(f"got: {res.usage}, cost ${res.request_cost:.6f}")
    return 0 if abs(res.request_cost - want) < 1e-12 else 1

sys.exit(asyncio.run(main()))
