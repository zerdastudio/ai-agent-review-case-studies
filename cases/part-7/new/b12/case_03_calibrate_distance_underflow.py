"""calibrate under numpy told to raise: the distance of two valid, nearly equal vectors is a FloatingPointError."""
import asyncio, os, shutil, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
import numpy as np
from vector_memory import calibrate

# every number is exact enough in float32: the cast in _unit does not underflow, the square in _distances does
TABLE = {"a": [1.0, 0.0], "a2": [1.0, 1e-25], "b": [0.9, 0.435], "c": [0.0, 1.0]}


class Table:
    model_id = "table@2"
    async def embed(self, texts, kind):
        return [TABLE[t] for t in texts]


async def measure():
    return await calibrate(Table(), duplicates=[("a", "a2")], paraphrases=[("a", "b")], unrelated=[("a", "c")])

calm = asyncio.run(measure())
print("numpy as it comes:  discriminates =", calm.discriminates, "problems =", calm.problems)
try:
    with np.errstate(all="raise"):
        got = asyncio.run(measure()).discriminates
except Exception as e:
    got = e
print("expected with numpy told to raise: True")
print("got:                              ", repr(got))
sys.exit(0 if got is True else 1)
