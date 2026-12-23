"""An OpenAI-compatible reply stopped by the provider's content filter (finish_reason "content_filter", no text) is
read as finish "stop" with empty text, so the router counts it as a failure of the model: three filtered requests
open the breaker of a healthy model and the next, harmless, request is kept away from it."""
import asyncio, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import Router, RoleBudget, KeyPool, CircuitBreaker, OpenAICompatTransport, FakeTransport
from llm_router.base import ModelSpec, Response, Usage

logging.getLogger("llm_router").setLevel(logging.CRITICAL)
tmp = tempfile.mkdtemp()
try:
    usage = {"prompt_tokens": 20, "completion_tokens": 0, "total_tokens": 20}

    async def create(messages, **kw):
        if "forbidden" in messages[-1]["content"]:
            return NS(choices=[NS(message=NS(content=None, refusal=None), finish_reason="content_filter")], usage=usage)
        return NS(choices=[NS(message=NS(content="fine answer", refusal=None), finish_reason="stop")],
                  usage={"prompt_tokens": 20, "completion_tokens": 5})
    oai = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    backup = FakeTransport({"b": [Response("backup answer", Usage(input=1, output=1))]})
    models = {"m": ModelSpec("m", "p", "m", input_per_m=1.0, output_per_m=1.0),
              "b": ModelSpec("b", "q", "b", input_per_m=1.0, output_per_m=1.0)}
    router = Router(models=models, chains={"r": ["m", "b"]}, budgets={"r": RoleBudget(100.0, None)},
                    pools={"p": KeyPool("p", [("K", "sk")]), "q": KeyPool("q", [("Q", "sq")])},
                    transports={"p": oai, "q": backup}, breaker=CircuitBreaker(3, 60.0))

    async def go():
        outcomes = []
        for _ in range(3):
            res = await router.complete("r", [{"role": "user", "content": "something forbidden"}])
            outcomes.append(res.attempts[0].outcome)
        res = await router.complete("r", [{"role": "user", "content": "a harmless question"}])
        return outcomes, res
    outcomes, res = asyncio.run(go())
    print("expected: a content-filtered reply treated like a refusal (outcome 'refused', breaker untouched);"
          " the harmless 4th request served by 'm'")
    print(f"got:      first-model outcomes {outcomes}; breaker {router.breaker.snapshot()}; "
          f"4th request served by {res.key!r} ({[(a.key, a.outcome) for a in res.attempts]})")
    sys.exit(1 if res.key != "m" else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
