import asyncio, logging, os, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router

seen = []
class Keep(logging.Handler):
    def emit(self, record): seen.append(record.getMessage())
logging.getLogger("llm_router").addHandler(Keep())

# a stand-in for the SDK client only: a compatible endpoint that writes its counts as decimal strings
async def create(**kw):
    return NS(choices=[NS(message=NS(content="fine", refusal=None), finish_reason="stop")],
              usage={"prompt_tokens": "1000.0", "completion_tokens": "500.0", "total_tokens": "1500.0"})

async def main():
    client = NS(chat=NS(completions=NS(create=create)))
    t = OpenAICompatTransport(client_factory=lambda key, url: client)
    router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=10, output_per_m=10)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(1.0)}, pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": t})
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    print("expected: cost $0.015000 (the counts are numbers), or at least a warning that it was priced at zero")
    print(f"got: cost ${res.request_cost:.6f}, usage total {res.usage.total}, warnings {seen}")
    return res.request_cost == 0 and not seen

sys.exit(1 if asyncio.run(main()) else 0)
