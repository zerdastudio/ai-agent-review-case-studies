import asyncio, os, sys, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import (ChainExhausted, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def main():
    models = {k: ModelSpec(k, "p-" + k, k, input_per_m=1, output_per_m=1) for k in "ab"}
    t = FakeTransport({"a": [Response("A", Usage(1, 1))], "b": [Response("B", Usage(1, 1))]})
    pools = {"p-a": KeyPool("p-a", [("A", "sa")], rpm=1, max_wait=0), "p-b": KeyPool("p-b", [("B", "sb")])}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0)}, pools=pools,
                    transports={"p-a": t, "p-b": t}, max_chain=1)
    msg = [{"role": "user", "content": "hi"}]
    await router.complete("r", msg)          # uses a's only request of the minute
    try:
        res = await router.complete("r", msg)
        got = f"answered by {res.key}; calls {[c[0] for c in t.calls]}"
        bug = False
    except ChainExhausted as e:
        got = f"ChainExhausted {[(x.key, x.outcome) for x in e.attempts]}; calls {[c[0] for c in t.calls]}"
        bug = True
    print("expected: a is skipped (no free key, never called), takes no place in max_chain=1, b answers")
    print("got:", got)
    return bug

sys.exit(1 if asyncio.run(main()) else 0)
