"""With numpy told to raise, a vector that the chain accepted is not stored: FloatingPointError comes out of the store."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, MemoryStore


class Small:
    model_id = "small@2"

    async def embed(self, texts, kind):
        return [[1.0, 1e-50] for _ in texts]    # finite, even length, not zero: a good vector


async def main(folder):
    vectors, stamp = await EmbedderChain([Small()]).embed(["one"])
    print("the chain accepts it:", vectors, stamp)
    got = []
    async with MemoryStore(os.path.join(folder, "m.db"), Small()) as store:
        for name in ("remember", "recall"):
            try:
                await getattr(store, name)("one")
                got.append("an answer")
            except FloatingPointError as e:
                got.append(f"FloatingPointError: {e}")
        print("expected: remember and recall answer; 1 active memory")
        print(f"got:      remember: {got[0]}; recall: {got[1]}; {(await store.stats())['active']} active memories")
    return 0 if got == ["an answer"] * 2 else 1


folder = tempfile.mkdtemp()
try:
    with np.errstate(all="raise"):
        code = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
