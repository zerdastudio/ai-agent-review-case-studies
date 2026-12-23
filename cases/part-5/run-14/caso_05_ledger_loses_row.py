import asyncio, json, os, shutil, sys, tempfile
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import FakeTransport, JsonlLedger, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage

async def main(d):
    path = os.path.join(d, "attempts.jsonl")
    # an error text with a lone surrogate, as os.fsdecode gives for an undecodable byte
    t = FakeTransport({"a": [OSError("cannot read " + os.fsdecode(b"cert\xff.pem"))],
                       "b": [Response("ok", Usage(1, 1))]})
    r = Router(models={k: ModelSpec(k, "p", k) for k in "ab"}, chains={"r": ["a", "b"]},
               budgets={"r": RoleBudget(1.0)}, pools={"p": KeyPool("p", [("k", "s")])}, transports={"p": t},
               on_attempt=JsonlLedger(path))
    res = await r.complete("r", [{"role": "user", "content": "x"}])
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line)["key"] for line in f]
    made = [a.key for a in res.attempts]
    print("expected in the ledger:", made)
    print("got in the ledger:     ", rows)
    return 1 if rows != made else 0

d = tempfile.mkdtemp()
try:
    code = asyncio.run(main(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
