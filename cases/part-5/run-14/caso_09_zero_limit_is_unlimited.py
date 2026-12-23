import asyncio, sys
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage

async def main():
    t = FakeTransport({"a": [Response("hi", Usage(1, 1))]})
    try:
        pool = KeyPool("p", [("k", "s")], rpm=0, rpd=0)   # "this key takes no request"
        r = Router(models={"a": ModelSpec("a", "p", "m")}, chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0)},
                   pools={"p": pool}, transports={"p": t})
    except ValueError as e:
        print("got: refused when built:", e)
        return 0
    for _ in range(100):
        await r.complete("r", [{"role": "user", "content": "x"}])
    print("expected: a limit of 0 refused (ValueError), or no request sent: only None means no limit")
    print(f"got: {len(t.calls)} requests sent on the key; buckets: rpm={pool.credentials[0].requests_minute}, "
          f"rpd={pool.credentials[0].requests_day}")
    return 1 if t.calls else 0

sys.exit(asyncio.run(main()))
