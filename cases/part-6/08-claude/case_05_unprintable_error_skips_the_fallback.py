"""An embedder's error whose text cannot be made (its __str__ fails) escapes the chain: the fallback is not asked."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class ProviderError(Exception):
    """Reads its message in the body of the reply, as SDK errors do."""
    def __init__(self, body):
        super().__init__(body)
        self.body = body

    def __str__(self):
        return self.body["error"]["message"]


class Primary:
    model_id = "primary@64"

    def __init__(self, body):
        self.body = body

    async def embed(self, texts, kind):
        raise ProviderError(self.body)


async def go(folder):
    got = {}
    for name, body in (("json body", {"error": {"message": "bad gateway"}}), ("html body", "<h1>502 Bad Gateway</h1>")):
        chain = EmbedderChain([Primary(body), HashingEmbedder(64, name="backup")])
        async with MemoryStore(os.path.join(folder, name[:4] + ".db"), chain) as s:
            try:
                d = await s.remember("The client pays invoices within 30 days.")
                text = f"{d.op} by {d.model_id}"
            except Exception as e:
                text = f"raised {type(e).__name__}: {e}"
            got[name] = (await s.stats())["active"]
            print(f"primary fails, {name}: expected add by backup@64, got {text}; memories stored: {got[name]}")
    return int(got["json body"] == 1 and got["html body"] == 0)

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("exit", code)
sys.exit(code)
