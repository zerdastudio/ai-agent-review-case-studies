import asyncio, logging, sys
from types import SimpleNamespace as NS
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import KeyPool, ModelSpec, RoleBudget, Router
from llm_router.transports import OpenAICompatTransport

warned = []
class H(logging.Handler):
    def emit(self, r): warned.append(r.getMessage())
logging.getLogger("llm_router").addHandler(H())

async def create(**kw):   # stand-in SDK client: counts written as decimal strings
    return NS(choices=[NS(message=NS(content="hi", refusal=None), finish_reason="stop")],
              usage={"prompt_tokens": "1000.0", "completion_tokens": "500.0"})

async def main():
    t = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    r = Router(models={"a": ModelSpec("a", "p", "m", input_per_m=10, output_per_m=10)}, chains={"r": ["a"]},
               budgets={"r": RoleBudget(1.0)}, pools={"p": KeyPool("p", [("k", "s")])}, transports={"p": t})
    res = await r.complete("r", [{"role": "user", "content": "x"}])
    print("expected: $0.015000 charged (a count written as a string is a number), or at least a warning")
    print(f"got: cost ${res.request_cost:.6f}, role spent ${res.role_spent:.6f}, usage {res.usage}, warnings {warned}")
    return 1 if res.role_spent == 0 and not warned else 0

sys.exit(asyncio.run(main()))
