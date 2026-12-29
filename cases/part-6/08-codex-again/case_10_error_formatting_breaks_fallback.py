"""Reporting a provider failure raises a second error and skips the backup."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class BrokenEmbedder:
    model_id = "broken@2"

    def __init__(self, detail):
        self.detail = detail

    async def embed(self, texts, kind):
        raise ValueError(self.detail)


async def attempt(path, detail):
    backup = HashingEmbedder(8)
    async with MemoryStore(path, EmbedderChain([BrokenEmbedder(detail), backup])) as store:
        try:
            decision = await store.remember("Outstanding invoice")
            outcome = decision.model_id
        except ValueError as exc:
            original = exc.__context__
            if isinstance(original, ValueError) and original.args == (detail,):
                outcome = "ValueError while formatting the provider failure"
            else:
                outcome = "other ValueError"
        return outcome, (await store.stats())["active"]


async def run(folder):
    plain = await attempt(folder / "plain.db", "provider failed")
    # The standard ValueError can carry this integer. Formatting it exceeds
    # Python's configured decimal-string limit, even without any logging.
    large = await attempt(folder / "large.db", 10 ** (sys.get_int_max_str_digits() + 1))
    print("Expected: both provider failures fall back and store one memory")
    print(f"Got: normal detail {plain!r}; oversized integer detail {large!r}")
    return int(plain == ("hashing-bow@8", 1)
               and large == ("ValueError while formatting the provider failure", 0))


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    if sys.get_int_max_str_digits() == 0 or sys.get_int_max_str_digits() > 4300:
        sys.set_int_max_str_digits(4300)
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
