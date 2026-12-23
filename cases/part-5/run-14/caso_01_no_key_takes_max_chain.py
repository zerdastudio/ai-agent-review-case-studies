import asyncio, sys
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import (ChainExhausted, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def main():
    models = {k: ModelSpec(k, "p" + k, k, input_per_m=1, output_per_m=1) for k in "ab"}
    t = FakeTransport({"b": [Response("fine", Usage(1, 1))]})
    pools = {"p" + k: KeyPool("p" + k, [(k, "secret-" + k)]) for k in "ab"}
    pools["pa"].cooldown(pools["pa"].credentials[0], 600)   # a has no key free: it is never called
    r = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0)}, pools=pools,
               transports={"pa": t, "pb": t}, max_chain=1)
    print("expected: a skipped without a call, b answers (max_chain=1 limits models CALLED)")
    try:
        res = await r.complete("r", [{"role": "user", "content": "hi"}])
    except ChainExhausted as e:
        print("got:", e, "| calls made:", t.calls)
        return 1
    print("got:", res.key, res.text)
    return 0

sys.exit(asyncio.run(main()))
