import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import (ChainExhausted, CircuitBreaker, KeyPool, ModelSpec, Response, RoleBudget, Router,
                        TransportError, Usage)

async def main():
    now = [1000.0]
    clock = lambda: now[0]
    calls = []
    async def transport(spec, key, messages, room):
        calls.append(spec.key)
        if spec.key == "a":
            now[0] += 30                      # a slow failing call: b's cooldown ends meanwhile
            raise TransportError("HTTP 400", status=400)
        return Response("B", Usage(1, 1))
    models = {k: ModelSpec(k, "p", k, input_per_m=1, output_per_m=1) for k in "ab"}
    breaker = CircuitBreaker(1, 60, clock=clock)
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(1.0, clock=clock)},
                    pools={"p": KeyPool("p", [("K", "s")], clock=clock)}, transports={"p": transport},
                    breaker=breaker, clock=clock)
    breaker.failure("b")                      # b is open
    now[0] += 45                              # 15 s of cooldown left when the request starts
    try:
        res = await router.complete("r", [{"role": "user", "content": "hi"}])
        got, bug = f"answered by {res.key}; calls {calls}", False
    except ChainExhausted as e:
        got, bug = f"ChainExhausted; calls {calls}; b's breaker when the chain ran out: {breaker.peek('b')!r}", True
    print("expected: when a has failed, b's cooldown is over, so b gets its trial and answers")
    print("got:", got)
    return bug

sys.exit(1 if asyncio.run(main()) else 0)
