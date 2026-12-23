"""A usage block whose counts are decimal strings ("1000.0"): the transport takes it as a usage block with numbers
(no 'priced at zero' warning), but every count is read as 0, so a billed call is charged $0 to the role."""
import asyncio, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import Router, RoleBudget, KeyPool, CircuitBreaker, OpenAICompatTransport
from llm_router.base import ModelSpec

tmp = tempfile.mkdtemp()
try:
    usage = {"prompt_tokens": "1000.0", "completion_tokens": "500.0", "total_tokens": "1500.0"}
    reply = NS(choices=[NS(message=NS(content="an answer", refusal=None), finish_reason="stop")], usage=usage)

    async def create(**kw):
        return reply
    transport = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    spec = ModelSpec("m", "p", "m", input_per_m=10.0, output_per_m=30.0)
    budget = RoleBudget(1.0, None)
    router = Router(models={"m": spec}, chains={"r": ["m"]}, budgets={"r": budget},
                    pools={"p": KeyPool("p", [("K", "sk")])}, transports={"p": transport})
    records = []
    h = logging.Handler(); h.emit = records.append
    logging.getLogger("llm_router").addHandler(h)
    res = asyncio.run(router.complete("r", [{"role": "user", "content": "hello"}]))
    warned = any("without usage" in r.getMessage() for r in records)
    billed = (1000 * 10.0 + 500 * 30.0) / 1e6
    print(f"expected: the call priced at its counts (${billed:.6f}), or priced at zero WITH the 'without usage' warning")
    print(f"got:      request_cost=${res.request_cost:.6f}, role spent=${budget.spent:.6f}, usage={res.usage}, "
          f"warning={warned}")
    sys.exit(1 if res.request_cost == 0 and not warned else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
