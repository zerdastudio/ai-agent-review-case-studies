import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import (ChainExhausted, CircuitBreaker, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget,
                        Router, TransportError, Usage)

async def main():
    models = {"a": ModelSpec("a", "p", "a", input_per_m=1, output_per_m=1, max_output_tokens=10, output_ceiling=100)}
    err = TransportError("HTTP 400", status=400)
    t = FakeTransport({"a": [err, Response("", Usage(5, 0, 0, 0, 10), finish="length"), err]})
    breaker = CircuitBreaker(2, 60)
    router = Router(models=models, chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0)},
                    pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": t}, breaker=breaker)
    outcomes = []
    for _ in range(2):
        try:
            await router.complete("r", [{"role": "user", "content": "hi"}])
        except ChainExhausted as e:
            outcomes += [x.outcome for x in e.attempts]
    state = breaker.snapshot()["a"]
    print("expected: error, answer (ends the run), error -> 1 failure in a row, closed (threshold 2)")
    print("got:", outcomes, "->", state)
    return state["open"]

sys.exit(1 if asyncio.run(main()) else 0)
