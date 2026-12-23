import asyncio, json, os, sys, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import (FakeTransport, JsonlLedger, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def main(path):
    models = {k: ModelSpec(k, "p", k, input_per_m=1, output_per_m=1) for k in "ab"}
    # an OS error text decoded with surrogateescape carries a lone surrogate
    bad = b"cannot read /certs/\xff".decode("utf-8", "surrogateescape")
    t = FakeTransport({"a": [OSError(bad)], "b": [Response("B", Usage(1, 1))]})
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0)},
                    pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": t}, on_attempt=JsonlLedger(path))
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    with open(path, encoding="utf-8") as f:
        rows = [(x["key"], x["outcome"]) for x in map(json.loads, f)]
    print("expected rows:", [(a.key, a.outcome) for a in res.attempts])
    print("got in the file:", rows)
    return len(rows) != len(res.attempts)

tmp = tempfile.mkdtemp()
try:
    bug = asyncio.run(main(os.path.join(tmp, "attempts.jsonl")))
finally:
    shutil.rmtree(tmp)
sys.exit(1 if bug else 0)
