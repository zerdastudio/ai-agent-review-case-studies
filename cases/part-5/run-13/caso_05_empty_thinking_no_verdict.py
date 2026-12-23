"""An empty answer is not counted against the breaker when the retry with more room finds no key."""
import asyncio, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import (CircuitBreaker, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage)

async def main():
    models = {"a": ModelSpec("a", "pa", "a", 1.0, 1.0, max_output_tokens=10, output_ceiling=100),
              "b": ModelSpec("b", "pb", "b", 1.0, 1.0)}
    fake = FakeTransport({"a": [Response("", Usage(1, reasoning=10), finish="length")],
                          "b": [Response("B", Usage(1, output=1))]})
    breaker = CircuitBreaker(threshold=1, cooldown=600)
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10)},
                    pools={"pa": KeyPool("pa", [("K", "a")], rpm=1, max_wait=0), "pb": KeyPool("pb", [("K", "b")])},
                    transports={"pa": fake, "pb": fake}, breaker=breaker)
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    print("attempts:", [(x.key, x.outcome) for x in res.attempts])
    print("expected: a gave no visible text and the request moved on: 1 failure, breaker open (threshold 1)")
    print("got: breaker", breaker.snapshot())
    return 0 if breaker.snapshot().get("a", {}).get("failures") == 1 else 1

sys.exit(asyncio.run(main()))
