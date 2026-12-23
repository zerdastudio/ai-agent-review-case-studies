import sys, os, asyncio, time
sys.path.insert(0, os.path.abspath("src"))
from email.utils import formatdate
from types import SimpleNamespace as NS
from llm_router import Router, ModelSpec, KeyPool, RoleBudget, ChainExhausted
from llm_router.transports import OpenAICompatTransport

class Busy(Exception):
    status_code = 429
    response = NS(headers={"retry-after": formatdate(time.time() + 3600, usegmt=True)})

sent = []
async def create(**kw):
    sent.append(1); raise Busy()

async def main():
    now = [1000.0]
    t = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    router = Router(models={"a": ModelSpec("a", "p", "m", 1.0, 1.0)}, chains={"r": ["a"]},
                    budgets={"r": RoleBudget(10)},
                    pools={"p": KeyPool("p", [("K", "s")], clock=lambda: now[0])}, transports={"p": t})
    for step in (0, 60):
        now[0] += step
        try: await router.complete("r", [{"role": "user", "content": "hi"}])
        except ChainExhausted as e: print(f"t+{step}s:", [a.outcome for a in e.attempts])
    print("expected: retry-after names a date 1 hour ahead, so 1 call sent; 60s later the key still rests")
    print("got: calls sent =", len(sent))
    return 1 if len(sent) > 1 else 0

sys.exit(asyncio.run(main()))
