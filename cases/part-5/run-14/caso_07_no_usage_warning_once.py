import asyncio, logging, sys
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router

warned = []
class H(logging.Handler):
    def emit(self, r): warned.append(r.getMessage())
logging.getLogger("llm_router").addHandler(H())

async def main():
    # the library's own FakeTransport repeats its last item: the same Response object each time
    reply = Response("hi", usage=None)
    r = Router(models={"a": ModelSpec("a", "p", "m", input_per_m=1, output_per_m=1)}, chains={"r": ["a"]},
               budgets={"r": RoleBudget(1.0)}, pools={"p": KeyPool("p", [("k", "s")])},
               transports={"p": FakeTransport({"a": [reply]})})
    for _ in range(3):
        await r.complete("r", [{"role": "user", "content": "x"}])
    n = sum("without usage" in w for w in warned)
    print("expected: 3 replies without usage, 3 warnings; the transport's Response still has usage=None")
    print(f"got: {n} warning(s); reply.usage = {reply.usage}")
    return 1 if n != 3 else 0

sys.exit(asyncio.run(main()))
