"""KeyPool.acquire never returns with an injected clock when a bucket is short by a float remainder.

Uses the real KeyPool (src/llm_router/limits.py) with a clock and a sleep of our own, as its docstring allows
("All clocks are injectable"). The sleep advances the clock by what it was asked, like tests/helpers.FakeClock.
"""
import asyncio
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.getcwd(), "src"))
from llm_router import KeyPool  # noqa: E402

work = tempfile.mkdtemp()   # nothing is written; kept to follow the rules of the exercise
os.rmdir(work)


class Stuck(Exception):
    pass


async def main():
    now = [1000.0]
    sleeps = [0]

    async def sleep(seconds):
        sleeps[0] += 1
        if sleeps[0] > 10000:
            raise Stuck
        now[0] += seconds

    pool = KeyPool("p", [("k", "secret")], rpm=7, max_wait=10.0, clock=lambda: now[0], sleep=sleep)
    for i in range(10):          # 7 fit at once; then the key must wait for a refill (about 8.6 s, under max_wait)
        try:
            got = await pool.acquire(1)
        except Stuck:
            print(f"expected: acquire #{i + 1} returns a key or None (max_wait=10s)")
            print(f"got: acquire never returned: {sleeps[0]} sleeps in a row, clock stuck at {now[0]!r}")
            return 1
        now[0] += 0.1
    print("expected: every acquire returns\ngot: every acquire returned")
    return 0


sys.exit(asyncio.run(main()))
