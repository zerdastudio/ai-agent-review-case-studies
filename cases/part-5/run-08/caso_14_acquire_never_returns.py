import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import KeyPool

class Stuck(Exception):
    pass

async def main():
    now, slept = [1000.0], []           # the same clock and start as tests/helpers.FakeClock
    async def sleep(seconds):
        slept.append(seconds)
        if len(slept) > 10000:          # guard of this script only: without it the loop does not end
            raise Stuck
        now[0] += seconds
    pool = KeyPool("p", [("K", "s")], rpm=7, max_wait=10, clock=lambda: now[0], sleep=sleep)
    for _ in range(7):
        await pool.acquire(1)           # the minute's 7 requests
    print("expected: acquire waits about 8.57 s for the next refill and returns the key")
    try:
        cred = await pool.acquire(1)
    except Stuck:
        print(f"got: still waiting after {len(slept)} sleeps; first {slept[0]:.4f}s, then {slept[-1]:.1e}s each, "
              f"clock stuck at {now[0]!r}")
        return True
    print(f"got: {cred.name if cred else None} after {len(slept)} sleeps")
    return cred is None

sys.exit(1 if asyncio.run(main()) else 0)
