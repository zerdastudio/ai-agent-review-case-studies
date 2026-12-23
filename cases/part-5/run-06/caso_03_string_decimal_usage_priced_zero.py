"""A usage block whose counts are strings such as "1000.0" is taken as 'has a number' (so no warning, usage is not
None) but every count is read as 0: each call is charged $0, silently, and the role spends past its cap."""
import asyncio, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import BudgetExhausted
from llm_router.base import ModelSpec
from llm_router.budget import RoleBudget
from llm_router.limits import KeyPool
from llm_router.router import Router
from llm_router.transports import OpenAICompatTransport

tmp = tempfile.mkdtemp()
try:
    usage = {"prompt_tokens": "1000.0", "completion_tokens": "1000.0", "total_tokens": "2000.0"}

    class Completions:
        async def create(self, **kw):
            return NS(choices=[NS(message=NS(content="answer", refusal=None), finish_reason="stop")], usage=usage)

    client = NS(chat=NS(completions=Completions()))
    transport = OpenAICompatTransport(client_factory=lambda key, url: client)
    spec = ModelSpec("m", "p", "m-model", input_per_m=1000.0, output_per_m=1000.0, max_output_tokens=1000)
    # real cost of one call at table prices: 1000*1000/1e6 + 1000*1000/1e6 = $2.00; cap $5 -> at most 2 calls
    budget = RoleBudget(5.0)
    warned = []
    h = logging.Handler(); h.emit = lambda rec: warned.append(rec.getMessage())
    logging.getLogger("llm_router").addHandler(h)
    router = Router(models={"m": spec}, chains={"r": ["m"]}, budgets={"r": budget},
                    pools={"p": KeyPool("p", [("K", "k")], max_wait=0)}, transports={"p": transport})
    msg = [{"role": "user", "content": "hi"}]
    served = 0
    for _ in range(6):
        try:
            asyncio.run(router.complete("r", msg)); served += 1
        except BudgetExhausted:
            break
    print("expected: each call billed 2000 tokens is charged $2.00 (or priced at zero WITH a warning); "
          "the $5 cap stops the role after 2 calls")
    print(f"got: {served} calls served, role spent ${budget.spent:.2f} on a $5.00 cap "
          f"(provider billed ${served * 2.0:.2f}); usage warnings: {[w for w in warned if 'usage' in w]}")
    sys.exit(1 if served > 2 else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
