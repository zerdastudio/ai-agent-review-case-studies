"""Token counts written as decimal strings pass the 'has a number' test but are read as 0: free and silent."""
import asyncio, sys, os, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
from llm_router import KeyPool, ModelSpec, OpenAICompatTransport, RoleBudget, Router

warnings = []
class H(logging.Handler):
    def emit(self, record): warnings.append(record.getMessage())
logging.getLogger("llm_router").addHandler(H())

async def create(**kw):
    usage = {"prompt_tokens": "1000.0", "completion_tokens": "500.0", "total_tokens": "1500.0"}
    return NS(choices=[NS(message=NS(content="answer", refusal=None), finish_reason="stop")], usage=usage)

async def main():
    transport = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "m", 10.0, 10.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(1)}, pools={"p": KeyPool("p", [("K", "s")])},
                    transports={"p": transport})
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    print("expected: cost $0.015 (the counts read), or at least a 'priced at zero' warning")
    print(f"got: cost ${res.request_cost}, role spent ${res.role_spent}, usage {res.usage}, warnings {warnings}")
    return 1 if res.request_cost == 0 and not warnings else 0

sys.exit(asyncio.run(main()))
