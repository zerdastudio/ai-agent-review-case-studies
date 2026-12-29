import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder

embed = HashingEmbedder()._one
word = "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645"      # one Persian word, written with a zero-width non-joiner
split = word.replace("\u200c", " ")                             # two words
print("expected: the joiner is neither a space nor punctuation, so the word is one word, unlike the two separate ones")
print(f"got: nonzero values {sum(x != 0 for x in embed(word))} for the word, {sum(x != 0 for x in embed(split))} for "
      f"the two words, same vector: {embed(word) == embed(split)}")
sys.exit(1 if embed(word) == embed(split) else 0)
