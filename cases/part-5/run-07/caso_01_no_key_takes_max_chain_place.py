"""A model skipped because no key is free (never called) still takes a place in max_chain."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import (ChainExhausted, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def main() -> int:
    models = {k: ModelSpec(k, k, k, input_per_m=1.0, output_per_m=1.0) for k in ("a", "b")}
    fake = FakeTransport({k: [Response(k.upper(), Usage(input=1, output=1))] for k in models})
    pools = {k: KeyPool(k, [(k, "secret-" + k)], rpm=1, max_wait=0) for k in models}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0, None)},
                    pools=pools, transports={k: fake for k in models}, max_chain=1)
    msg = [{"role": "user", "content": "hi"}]
    await router.complete("r", msg)        # uses a's only request this minute
    fake.calls.clear()
    print("expected: a has no free key and is not called, so b serves (max_chain counts models called)")
    try:
        result = await router.complete("r", msg)
    except ChainExhausted as e:
        print(f"got: ChainExhausted {[(a.key, a.outcome) for a in e.attempts]}; transports called: {fake.calls}")
        return 1
    print(f"got: served by {result.key}")
    return 0

sys.exit(asyncio.run(main()))
