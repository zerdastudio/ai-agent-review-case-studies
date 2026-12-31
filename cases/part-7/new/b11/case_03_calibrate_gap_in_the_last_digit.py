"""Two pairs with the same cosine (exactly 1/2) must not be "separated" by calibrate."""
import asyncio, os, sys
from fractions import Fraction
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, calibrate

PARAPHRASE = ("invoice monday", "invoice friday")                 # one word shared, 2 words and 2 words
UNRELATED = ("server", "server backup kernel network")            # one word shared, 1 word and 4 words


def cosine_squared(a, b):
    """Exact, from the whole numbers that the embedder normalises (each word is +1 or -1 in one place)."""
    a, b = [[(x > 0) - (x < 0) for x in v] for v in (a, b)]
    dot = sum(x * y for x, y in zip(a, b))
    return Fraction(dot * dot, sum(map(abs, a)) * sum(map(abs, b)))


async def main():
    embedder = HashingEmbedder(4096)
    exact = [cosine_squared(*await embedder.embed(list(p), "document")) for p in (PARAPHRASE, UNRELATED)]
    assert exact == [Fraction(1, 4)] * 2, exact                   # cosine 1/2, distance 1/2, for both
    result = await calibrate(embedder, paraphrases=[PARAPHRASE], unrelated=[UNRELATED])
    para, unrel = result.worst("paraphrases", max), result.worst("unrelated", min)
    print("exact distance of both pairs: 1/2")
    print(f"measured: paraphrase {para!r}, unrelated {unrel!r}")
    print("expected: no threshold separates them, 'do not trust these thresholds', nothing suggested")
    print(f"got: discriminates={result.discriminates}, suggested_merge={result.suggested_merge!r}, "
          f"problems={result.problems}")
    print("\n".join(result.report().splitlines()[-3:]))
    return int(result.discriminates)

sys.exit(asyncio.run(main()))
