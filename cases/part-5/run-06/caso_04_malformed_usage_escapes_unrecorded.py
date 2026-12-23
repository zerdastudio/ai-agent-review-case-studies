"""A transport's Response whose Usage holds a non-number (None, as from a provider's null field mapped by a
hand-written transport) makes complete() raise TypeError after the call was sent: the attempt is never written
to the ledger, and the next model of the chain is never tried."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import FakeTransport, Response, Usage, JsonlLedger
from llm_router.base import ModelSpec
from llm_router.budget import RoleBudget
from llm_router.limits import KeyPool
from llm_router.router import Router

tmp = tempfile.mkdtemp()
try:
    ledger_path = os.path.join(tmp, "attempts.jsonl")
    sent = []

    async def sloppy(spec, api_key, messages, room):   # a hand-written transport (README: "a small function")
        sent.append(spec.key)
        return Response(text="x", usage=Usage(input=None, output=5))

    honest = FakeTransport({"b": [Response(text="B", usage=Usage(input=1, output=1))]})
    models = {"a": ModelSpec("a", "pa", "a-model", 1.0, 1.0, max_output_tokens=10),
              "b": ModelSpec("b", "pb", "b-model", 1.0, 1.0, max_output_tokens=10)}
    budget = RoleBudget(10.0)
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": budget},
                    pools={"pa": KeyPool("pa", [("KA", "ka")]), "pb": KeyPool("pb", [("KB", "kb")])},
                    transports={"pa": sloppy, "pb": honest}, on_attempt=JsonlLedger(ledger_path))
    try:
        res = asyncio.run(router.complete("r", [{"role": "user", "content": "hi"}]))
        got = f"answered by {res.key}"
    except Exception as e:
        got = f"raised {type(e).__name__}: {e}"
    rows = open(ledger_path).read().splitlines() if os.path.exists(ledger_path) else []
    print("expected: the malformed answer of 'a' is handled like the other malformed answers (a ledger row for it, "
          "and the request goes on to 'b'), not an exception out of complete()")
    print(f"got: {got}; calls sent: {sent}; ledger rows: {len(rows)}; reserved left: {budget.reserved}")
    sys.exit(1 if (len(rows) == 0 or got.startswith("raised")) else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
