"""A router built by hand with a rate limit of 0 is accepted, and the key is then not limited at all."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import ChainExhausted, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router

async def main() -> int:
    print("expected: rpm=0 (a limit below 1) is refused when built, or the key takes no request")
    fake = FakeTransport({"a": [Response("x")]})
    try:
        router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1.0, output_per_m=1.0)},
                        chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0, None)},
                        pools={"p": KeyPool("p", [("k", "s")], rpm=0, max_wait=0)}, transports={"p": fake})
    except ValueError as e:
        print("got: refused:", e)
        return 0
    for _ in range(100):
        try:
            await router.complete("r", [{"role": "user", "content": "hi"}])
        except ChainExhausted:
            pass
    print(f"got: router built, {len(fake.calls)} of 100 requests sent")
    return 1 if fake.calls else 0

sys.exit(asyncio.run(main()))
