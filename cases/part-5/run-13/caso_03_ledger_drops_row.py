"""An error text with a lone surrogate makes JsonlLedger lose the attempt's row."""
import asyncio, sys, tempfile, shutil, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import (FakeTransport, JsonlLedger, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def main(path):
    models = {k: ModelSpec(k, "p", k, 1.0, 1.0) for k in ("a", "b")}
    # what Python gives for an undecodable byte (surrogateescape), e.g. in a file name or a raw error body
    bad = OSError("cannot read " + b"cert-\xff.pem".decode("utf-8", "surrogateescape"))
    fake = FakeTransport({"a": [bad], "b": [Response("B", Usage(1, output=1))]})
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10)},
                    pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": fake}, on_attempt=JsonlLedger(path))
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    want = [(x.key, x.outcome) for x in res.attempts]
    got = [(x["key"], x["outcome"]) for x in rows]
    print("expected ledger rows:", want)
    print("got ledger rows:     ", got)
    return 0 if got == want else 1

tmp = tempfile.mkdtemp()
try:
    code = asyncio.run(main(os.path.join(tmp, "attempts.jsonl")))
finally:
    shutil.rmtree(tmp)
sys.exit(code)
