"""HashingEmbedder: 'every word adds or takes 1', but a list of words (among them 'not') adds nothing."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore

async def go(d):
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder(4096)) as s:
        await s.remember("Deploys are allowed on Fridays")
        dec = await s.remember("Deploys are not allowed on Fridays")
        return dec, [h.text for h in await s.recall("deploys")]

d = tempfile.mkdtemp()
try:
    dec, texts = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: 'not' adds or takes 1 in one of 4096 places, so the distance is above 0")
print(f"got: {dec.op} at distance {dec.distance}; stored: {texts}")
sys.exit(1 if dec.distance == 0 else 0)
