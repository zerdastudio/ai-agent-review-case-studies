import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)

async def distance(tmp, name, first, second):
    async with MemoryStore(os.path.join(tmp, name), HashingEmbedder()) as s:
        await s.remember(first)
        d = await s.remember(second)
        return d.op, round(d.distance, 3)

async def go(tmp):
    control = await distance(tmp, "a", "friday bus ticket", "friday bus delay")
    shared = await distance(tmp, "b", "friday train ticket", "friday train delay")
    dropped = await distance(tmp, "c", "ticket", "ticket friday train")
    async with MemoryStore(os.path.join(tmp, "d"), HashingEmbedder()) as s:
        try: alone = (await s.remember("Friday train")).op
        except EmbeddingError: alone = "EmbeddingError"
    print("expected: two of three words shared, texts come out close:", control, "(friday bus ticket / friday bus delay)")
    print("got     : the same with 'train' for 'bus'               :", shared)
    print("expected: 'ticket' then 'ticket friday train': not distance 0 | got:", dropped)
    print("expected: remember('Friday train') adds it                    | got:", alone)
    return control[1] < 0.5 and shared[1] > 0.99 and dropped == ("update", 0.0) and alone == "EmbeddingError"

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
