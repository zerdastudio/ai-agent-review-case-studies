"""KeyPool(rpm=0 / rpd=0) is accepted and gives the key no limit at all."""
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import ChainExhausted, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage

async def main():
    fake = FakeTransport({"a": [Response("A", Usage(1, output=1))]})
    try:
        pool = KeyPool("p", [("K", "s")], rpm=0, rpd=0, max_wait=0)
        router = Router(models={"a": ModelSpec("a", "p", "m", 1.0, 1.0)}, chains={"r": ["a"]},
                        budgets={"r": RoleBudget(10)}, pools={"p": pool}, transports={"p": fake})
    except ValueError as e:
        print("got: refused at build:", e)
        return 0
    for _ in range(100):
        try:
            await router.complete("r", [{"role": "user", "content": "hi"}])
        except ChainExhausted:
            break
    print("expected: a limit of 0 is refused when built (it is below 1), or the key takes no request")
    print(f"got: built; the key took {len(fake.calls)} of 100 requests; buckets {pool.credentials[0].requests_minute}, "
          f"{pool.credentials[0].requests_day}")
    return 1 if fake.calls else 0

sys.exit(asyncio.run(main()))
