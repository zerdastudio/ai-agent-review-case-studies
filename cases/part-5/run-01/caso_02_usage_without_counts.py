import sys, os, asyncio, logging
sys.path.insert(0, os.path.abspath("src"))
from types import SimpleNamespace as NS
from llm_router import Router, ModelSpec, KeyPool, RoleBudget
from llm_router.transports import OpenAICompatTransport

seen = []
class Grab(logging.Handler):
    def emit(self, record): seen.append(record.getMessage())
logging.getLogger("llm_router").addHandler(Grab())

# every count null, plus one number that is not a token count (a timing)
USAGE = {"prompt_tokens": None, "completion_tokens": None, "total_tokens": None, "queue_time": 0.02}

async def create(**kw):
    return NS(choices=[NS(message=NS(content="answer", refusal=None), finish_reason="stop")], usage=USAGE)

async def main():
    t = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "m", 10.0, 10.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(10)}, pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": t})
    r = await router.complete("r", [{"role": "user", "content": "hi"}])
    warned = any("without usage" in m for m in seen)
    print("expected: no count in the block -> priced at zero WITH a warning")
    print(f"got: cost={r.request_cost} usage={r.usage} warned={warned}")
    return 0 if warned else 1

sys.exit(asyncio.run(main()))
