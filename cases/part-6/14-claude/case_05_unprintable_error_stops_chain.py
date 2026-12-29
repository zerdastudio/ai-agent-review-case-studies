import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)

class ProviderError(Exception):      # its message reads the reply, and a refused connection has none
    def __init__(self, response=None):
        super().__init__()
        self.response = response
    def __str__(self):
        return f"HTTP {self.response.status_code}"
class PlainError(Exception): pass
class Down:
    model_id = "primary@64"
    def __init__(self, error): self.error = error
    async def embed(self, texts, kind): raise self.error

async def attempt(path, error):
    async with MemoryStore(path, EmbedderChain([Down(error), HashingEmbedder(64, name="backup")])) as s:
        try: got = (await s.remember("the client pays in 30 days")).model_id
        except Exception as e: got = type(e).__name__
        return got, (await s.stats())["active"]

async def go(tmp):
    plain = await attempt(os.path.join(tmp, "a.db"), PlainError("down"))
    broken = await attempt(os.path.join(tmp, "b.db"), ProviderError())
    print("expected: the primary fails, the backup answers (stamp, active memories):", plain)
    print("got     : when the error's own message cannot be built                  :", broken)
    return plain == ("backup@64", 1) and broken != plain

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
