import sys, os, asyncio, tempfile, shutil, json
sys.path.insert(0, os.path.abspath("src"))
from llm_router import Router, ModelSpec, KeyPool, RoleBudget, FakeTransport, Response, JsonlLedger

async def main(d):
    path = os.path.join(d, "a.jsonl")
    # an error body decoded from JSON can hold a lone surrogate ("\ud83d": half an emoji, cut off)
    bad = RuntimeError(json.loads('"upstream said: \\ud83d"'))
    t = FakeTransport({"a": [bad], "b": [Response("B")]})
    router = Router(models={k: ModelSpec(k, "p", k, 1.0, 1.0) for k in "ab"}, chains={"r": ["a", "b"]},
                    budgets={"r": RoleBudget(10)}, pools={"p": KeyPool("p", [("K", "s")])},
                    transports={"p": t}, on_attempt=JsonlLedger(path))
    r = await router.complete("r", [{"role": "user", "content": "hi"}])
    made = [(a.key, a.outcome) for a in r.attempts]
    with open(path, encoding="utf-8") as f:
        rows = [(x["key"], x["outcome"]) for x in map(json.loads, f)]
    print("expected ledger:", made); print("got ledger:     ", rows)
    return 0 if rows == made else 1

d = tempfile.mkdtemp()
try: code = asyncio.run(main(d))
finally: shutil.rmtree(d)
sys.exit(code)
