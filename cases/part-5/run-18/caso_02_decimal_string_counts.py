"""A usage block whose counts are decimal strings ("1200.0") counts as having numbers in it, so the reply is not
flagged as having no usage. But every count is then read as 0: the call is charged $0 against the cap and written
to the ledger at cost 0, with no warning."""
import asyncio, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from llm_router import KeyPool, ModelSpec, RoleBudget, Router  # noqa: E402
from llm_router.transports import OpenAICompatTransport        # noqa: E402

tmp = tempfile.mkdtemp()
try:
    class Completions:   # stands in for the SDK client: no network
        async def create(self, **kw):
            msg = NS(content="an answer", refusal=None)
            return NS(choices=[NS(message=msg, finish_reason="stop")],
                      usage={"prompt_tokens": "1200.0", "completion_tokens": "300.0", "total_tokens": "1500.0"})
    client = NS(chat=NS(completions=Completions()))
    transport = OpenAICompatTransport(client_factory=lambda key, url: client)
    spec = ModelSpec("m", "p", "m", input_per_m=10.0, output_per_m=30.0)
    rows = []
    warned = []
    h = logging.Handler(); h.emit = lambda r: warned.append(r.getMessage())
    logging.getLogger("llm_router").addHandler(h)
    budget = RoleBudget(1.0, 3600)
    router = Router(models={"m": spec}, chains={"r": ["m"]}, budgets={"r": budget},
                    pools={"p": KeyPool("p", [("K", "secret")])}, transports={"p": transport},
                    on_attempt=rows.append)
    res = asyncio.run(router.complete("r", [{"role": "user", "content": "hi"}]))
    expected = (1200 * 10.0 + 300 * 30.0) / 1e6
    print(f"expected: usage input=1200 output=300, cost ${expected:.6f} charged and in the ledger")
    print(f"got:      usage={res.usage}, ledger cost=${rows[-1].cost:.6f}, role spent=${budget.spent:.6f}, "
          f"warnings={warned}")
    sys.exit(0 if abs(rows[-1].cost - expected) < 1e-12 else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
