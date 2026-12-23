import asyncio, sys
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage

async def broken(spec, key, messages, room):
    # the transport awaits something of its own that was cancelled (a shared token refresh, say)
    refresh = asyncio.get_running_loop().create_future()
    refresh.cancel()
    await refresh

async def main():
    rows = []
    r = Router(models={"a": ModelSpec("a", "p", "m"), "b": ModelSpec("b", "q", "m")}, chains={"r": ["a", "b"]},
               budgets={"r": RoleBudget(1.0)},
               pools={"p": KeyPool("p", [("k", "s")]), "q": KeyPool("q", [("k2", "s2")])},
               transports={"p": broken, "q": FakeTransport({"b": [Response("ok", Usage(1, 1))]})},
               on_attempt=rows.append)
    print("expected: nobody cancelled the request, so 'a' counts as failed and 'b' answers")
    try:
        res = await r.complete("r", [{"role": "user", "content": "x"}])
    except asyncio.CancelledError:
        print(f"got: CancelledError out of complete(); request task cancelling()={asyncio.current_task().cancelling()};"
              f" ledger={[(a.key, a.outcome, a.error) for a in rows]}; breaker={r.breaker.snapshot()}")
        return 1
    print("got:", res.key, [(a.key, a.outcome) for a in res.attempts])
    return 0

sys.exit(asyncio.run(main()))
