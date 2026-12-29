import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)

import types
from vector_memory.calibrate import main


class InvalidURL(Exception):
    """What httpx raises while the OpenAI client is built with a malformed base_url (it is not a ValueError)."""


class AsyncOpenAI:   # stands in for the SDK only: OpenAIEmbedder and main are the real ones
    def __init__(self, api_key=None, base_url=None, max_retries=None):
        if base_url and not base_url.rsplit(":", 1)[-1].split("/")[0].isdigit():
            raise InvalidURL("Invalid port: 'port'")


sys.modules["openai"] = types.SimpleNamespace(AsyncOpenAI=AsyncOpenAI)
os.environ["OPENAI_API_KEY"] = "test"
folder = tempfile.mkdtemp()
try:
    path = os.path.join(folder, "pairs.toml")
    with open(path, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n')
    try:
        code = main([path, "--base-url", "http://localhost:port/v1"])
        how = "returned"
    except SystemExit as e:
        code, how = e.code, "SystemExit"
    except Exception as e:
        code, how = 1, f"uncaught {type(e).__name__}: {e} (the interpreter exits with 1)"
finally:
    shutil.rmtree(folder)
print("expected: exit code 2, nothing was measured because of the setup (a malformed --base-url)")
print(f"got:      exit code {code}, {how}")
sys.exit(1 if code == 1 else 0)
