"""A model skipped because no key is free still uses up a place in max_chain."""
import asyncio, sys, tempfile, shutil, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import (ChainExhausted, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def main():
    models = {k: ModelSpec(k, "p-" + k, k, 1.0, 1.0) for k in ("a", "b")}
    fake = FakeTransport({"a": [Response("A", Usage(1, output=1))], "b": [Response("B", Usage(1, output=1))]})
    pools = {m.provider: KeyPool(m.provider, [("K", m.key)], rpm=1, max_wait=0) for m in models.values()}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10)}, pools=pools,
                    transports={m.provider: fake for m in models.values()}, max_chain=1)
    msg = [{"role": "user", "content": "hi"}]
    await router.complete("r", msg)            # uses a's only request of this minute
    print("expected: a is skipped (no key free, never called), b serves the request")
    try:
        res = await router.complete("r", msg)
        print("got:", res.key, [(x.key, x.outcome) for x in res.attempts]); return 0
    except ChainExhausted as e:
        print("got: ChainExhausted", [(x.key, x.outcome) for x in e.attempts], "calls made:", fake.calls); return 1

sys.exit(asyncio.run(main()))
