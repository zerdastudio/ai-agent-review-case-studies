import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from types import SimpleNamespace as NS
from llm_router import *
from llm_router import (CircuitBreaker, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router,
                        TransportError, Usage)

MSG = [{"role": "user", "content": "hello"}]
OK = Usage(input=1000, output=100)


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    async def sleep(self, s):
        self.t += s


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)


TMP = tempfile.mkdtemp()

# max_output_tokens=-1 ("no limit" for some local servers and client libraries): what is reserved, what is spent?
async def calls(room):
    sent, held, seen = [], [], []

    async def transport(spec, key, messages, max_output_tokens):   # a server that takes a negative room as "no limit"
        sent.append(max_output_tokens)
        await asyncio.sleep(0.01)
        held.append(budget.reserved)
        return Response("a long answer", Usage(input=20, output=2000))      # $0.02002

    budget = RoleBudget(0.05, None)
    router = Router(models={"a": ModelSpec("a", "p", "a", 1.0, 10.0)}, chains={"r": ["a"]}, budgets={"r": budget},
                    pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": transport}, on_attempt=seen.append)
    ends = await asyncio.gather(*(router.complete("r", MSG, max_output_tokens=room) for _ in range(10)),
                                return_exceptions=True)
    refused = sum(isinstance(e, (BudgetExhausted, ValueError)) for e in ends)
    return {"sent": len(sent), "refused": refused, "held in flight": round(max(held, default=0), 6),
            "spent": round(budget.spent, 5)}

async def main():
    control, got = await calls(2000), await calls(-1)
    print("ten requests together on a cap of $0.05; each answer costs $0.02")
    print("control, max_output_tokens=2000:", control)
    print("expected, max_output_tokens=-1 : refused, or reserved for what they can cost: spent <= 0.05")
    print("got                            :", got)
    return control["spent"] <= 0.05 < got["spent"]

finish(asyncio.run(main()))
