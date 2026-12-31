"""Two pairs at the same cosine distance (0.5) must not be "separated" by calibrate."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder  # noqa: E402
from vector_memory.calibrate import calibrate  # noqa: E402

# Bags of words, no stop words. cosine = shared / sqrt(words of one * words of the other)
TWO_TWO = ("red apple", "red train")                 # 1 / sqrt(2 * 2) = 0.5
ONE_FOUR = ("river", "river stone cloud window")     # 1 / sqrt(1 * 4) = 0.5


def exact(e, a, b):
    """The cosine from the signed word counts, that are whole numbers: no rounding before the last step."""
    u, v = ([round(x / min(abs(y) for y in w if y)) for x in w] for w in (e._one(a), e._one(b)))
    dot, uu, vv = sum(x * y for x, y in zip(u, v)), sum(x * x for x in u), sum(x * x for x in v)
    return dot * dot, uu * vv, dot


async def main():
    e = HashingEmbedder(4096)
    for a, b in (TWO_TWO, ONE_FOUR):
        num, den, dot = exact(e, a, b)
        assert dot > 0 and num * 4 == den, "the pair is not at cosine 1/2: the case is built wrong"
    bad = False
    for name, para, unrel in (("A", TWO_TWO, ONE_FOUR), ("B", ONE_FOUR, TWO_TWO)):
        r = await calibrate(e, paraphrases=[para], unrelated=[unrel])
        p, u = r.distances["paraphrases"][0][2], r.distances["unrelated"][0][2]
        ok = not r.discriminates and r.suggested_merge is None and r.problems
        bad = bad or not ok
        print(f"{name}: paraphrase {p!r}, unrelated {u!r}, both exactly 0.5")
        print("   expected: no gap, no merge threshold, 'do not trust these thresholds'")
        print(f"   got:      discriminates={r.discriminates}, suggested_merge={r.suggested_merge!r}, "
              f"problems={r.problems}")
        print(f"   report:   {r.report().splitlines()[-1]}")
    return 1 if bad else 0


sys.exit(asyncio.run(main()))
