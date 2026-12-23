"""The ledger table cuts names at 34 characters, so two models print as the same one."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
import llm_router
from llm_router import *
logging.disable(logging.CRITICAL)
MSG = [{"role": "user", "content": "hello"}]
OK = Usage(input=1000, output=100)


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def router_of(transport, chain, clock, *, cap=10.0, window=3600.0, on_attempt=None, max_chain=5, threshold=3):
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "secret-" + k)], clock=clock, sleep=clock.sleep)
                         for k in chain},
                  transports={"p-" + k: transport for k in chain}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def finish(expected, got, bad):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if bad else "no defect")
    return 1 if bad else 0

import contextlib
import io
from llm_router.ledger import main as table


def main(folder):
    path = os.path.join(folder, "attempts.jsonl")
    ledger = JsonlLedger(path)
    names = ("meta-llama/llama-3.3-70b-instruct", "meta-llama/llama-3.3-70b-instruct:free")
    for name, cost in zip(names, (0.01, 0.0)):
        ledger(llm_router.Attempt("r", "k", "openrouter", name, "ok", cost=cost, duration_ms=100))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        table([path])
    print(out.getvalue())
    shown = [line.split()[0] for line in out.getvalue().splitlines()[1:]]
    wanted = sorted("openrouter/" + n for n in names)
    return finish(f"one row for each model, told apart: {wanted}", f"{shown}", len(set(shown)) != 2)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
