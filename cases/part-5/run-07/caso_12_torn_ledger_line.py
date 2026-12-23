"""After a write cut short (disk full), JsonlLedger glues the next row to the fragment: it is lost, and
summarize() cannot read the ledger any more. The partial write is real: a file-size limit stands in for the disk."""
import asyncio, logging, os, resource, shutil, signal, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import (FakeTransport, JsonlLedger, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage,
                        summarize)

# the router's warning must not go to stderr while the limit holds: stderr may be a file too
logging.getLogger("llm_router").addHandler(logging.NullHandler())

async def main() -> int:
    folder = tempfile.mkdtemp()
    try:
        path = os.path.join(folder, "attempts.jsonl")
        fake = FakeTransport({"a": [Response("x", Usage(input=10, output=5))]})
        router = Router(models={"a": ModelSpec("a", "p", "a", input_per_m=1.0, output_per_m=1.0)},
                        chains={"r": ["a"]}, budgets={"r": RoleBudget(1.0, None)},
                        pools={"p": KeyPool("p", [("k", "s")])}, transports={"p": fake},
                        on_attempt=JsonlLedger(path))
        msg = [{"role": "user", "content": "hi"}]
        await router.complete("r", msg)                       # row 1: written whole

        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        old = resource.getrlimit(resource.RLIMIT_FSIZE)
        resource.setrlimit(resource.RLIMIT_FSIZE, (os.path.getsize(path) + 40, old[1]))
        await router.complete("r", msg)                       # row 2: the "disk" fills after 40 bytes
        resource.setrlimit(resource.RLIMIT_FSIZE, old)        # space again

        await router.complete("r", msg)                       # row 3: written without any error
        lines = pathlib.Path(path).read_text().splitlines()
        print("expected: rows 1 and 3 are whole lines, and summarize() counts them")
        print(f"got: {len(lines)} lines; line 2 starts {lines[1][:60]!r}")
        try:
            rows = summarize(path)
        except ValueError as e:
            print(f"got: summarize() raised {type(e).__name__}: {e}")
            return 1
        print("got: attempts counted =", rows[0]["attempts"])
        return 0 if rows[0]["attempts"] >= 2 else 1
    finally:
        shutil.rmtree(folder)

sys.exit(asyncio.run(main()))
