"""A reply without usage is changed in place, so the same object returned again is priced at zero silently."""
import asyncio, logging, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import FakeTransport, KeyPool, ModelSpec, Response, RoleBudget, Router

seen = []
class Keep(logging.Handler):
    def emit(self, record):
        seen.append(record.getMessage())

async def main() -> int:
    logging.getLogger("llm_router").addHandler(Keep())
    fake = FakeTransport({"a": [Response("x", None)]})     # the last item repeats
    router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1.0, output_per_m=1.0)},
                    chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0, None)},
                    pools={"p": KeyPool("p", [("k", "s")])}, transports={"p": fake})
    for _ in range(3):
        await router.complete("r", [{"role": "user", "content": "hi"}])
    n = sum("without usage" in m for m in seen)
    print("expected: 3 replies without usage, 3 warnings")
    print(f"got: {n} warning(s)")
    return 1 if n < 3 else 0

sys.exit(asyncio.run(main()))
