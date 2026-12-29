"""calibrate's command line exits with 1 when the client cannot even be built."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


import subprocess
PROVIDER = """
class InvalidURL(Exception):          # what httpx raises, and AsyncOpenAI(base_url=...) lets through
    pass

class AsyncOpenAI:                    # stands in for the SDK: like the real one, it parses base_url when built
    def __init__(self, *, api_key=None, base_url=None, max_retries=2):
        port = (base_url or "http://h:1/").split("//")[1].split("/")[0].partition(":")[2]
        if port and not port.isdigit():
            raise InvalidURL(f"Invalid port: {port!r}")
"""


async def main(folder):
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write(PROVIDER)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=os.pathsep.join([sys.path[0], folder]))
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url",
                        "http://localhost:PORT/v1"], env=env, capture_output=True, text=True, timeout=20)
    print("nothing was measured, because of the setup: expected exit code 2 (or 3), never 1")
    print("got exit code", p.returncode, "| stdout:", repr(p.stdout), "| last line of stderr:",
          p.stderr.strip().splitlines()[-1])
    return p.returncode == 1 and "InvalidURL" in p.stderr


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
