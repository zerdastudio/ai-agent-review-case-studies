"""Recount the agreement between the two readers of case 3 from its public table.

units.tsv   one row per unit on the 12 critiques that both readers read: a pair of rows (one per reader) that the
            pairing put together, or a row of one reader that found no partner (`unpaired`, the other reader's
            columns are `-`). For each reader: the outcome and the type it gave the finding.
              critique       C01..C12, in no meaningful order
              critic_family  the model family of the critic that wrote the critique
              paired_by      label (the two rows carry the same label), quote (their quotes fall in the same
                             block of text), or unpaired

The table holds no file names, no labels and no quotes. The pairing needs the critiques' text and is not redone
here: the table holds its result, including the one wrong pair the case reports in its limits. The counts on the
21 critiques read by one reader only, and the reasons of the findings not taken, are not in the table.

The 95% intervals were added after v1.0. The 12 critiques are resampled with repetition, 10,000 times from a fixed
seed, each with all its pairs, and the interval runs between the 2.5th and the 97.5th percentile. The difference
between the two kappas is taken inside each resample. Twelve critiques are few: the intervals are rough, and
percentile intervals tend to come out too narrow.

Usage: python3 recount.py        (standard library only)
"""
import csv
import os
import random
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
READERS = (("openai_reader", "OpenAI-family reader"), ("google_reader", "Google-family reader"))
SEED, RESAMPLES, MAX_DISCARDED = 20261219, 10000, 100


def intervals(draw, names):
    """95% percentile intervals by resampling. `draw(rng)` makes one resample and returns one value per name, None
    where the quantity is not defined. Every name keeps its first 10,000 defined values; sorted, the interval is
    v[250] to v[9749]. More than 100 undefined before that: no interval. `draw` always takes the same number of
    random() calls, so each name gets what it would get from a generator of its own started at the same seed."""
    rng = random.Random(SEED)
    vals, bad, running = {k: [] for k in names}, dict.fromkeys(names, 0), list(names)
    while running:
        out = draw(rng)
        for k in list(running):
            if out[k] is None:
                bad[k] += 1
                if bad[k] > MAX_DISCARDED:
                    running.remove(k)
            else:
                vals[k].append(out[k])
                if len(vals[k]) == RESAMPLES:
                    running.remove(k)
    res = {}
    for k in names:
        v = sorted(vals[k])
        res[k] = (v[250], v[9749], bad[k]) if len(v) == RESAMPLES else (None, None, bad[k])
    return res


def pick(xs, rng):
    """One resample of a list, same size, with repetition. Only random() is used: its sequence is the same on every
    Python version."""
    n = len(xs)
    return [xs[int(rng.random() * n)] for _ in range(n)]


def kappa(pairs):
    n = len(pairs)
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    observed = Fraction(sum(a == b for a, b in pairs), n)
    expected = Fraction(sum(c * right[v] for v, c in left.items()), n * n)
    return float((observed - expected) / (1 - expected))


def rate(x, y):
    return f"{x}/{y} ({100 * x / y:.1f}%)"


def two(x):
    return f"{round(x, 2) + 0.0:.2f}"


def main():
    with open(os.path.join(HERE, "units.tsv"), encoding="utf-8", newline="") as f:
        units = list(csv.DictReader(f, delimiter="\t"))
    crit = {u["critique"]: u["critic_family"] for u in units}
    print(f"critiques read by both readers: {len(crit)} {dict(Counter(crit.values()))}")

    print("\n1. every row of each reader on those critiques")
    for key, name in READERS:
        rows = [u for u in units if u[f"outcome_{key}"] != "-"]
        print(f"  {name}: {len(rows)} rows")
        for field in ("outcome", "type"):
            c = Counter(u[f"{field}_{key}"] for u in rows)
            print(f"    {field}: " + "; ".join(f"{v} {rate(n, len(rows))}" for v, n in c.most_common()))

    pairs = [u for u in units if u["paired_by"] != "unpaired"]
    alone = [u for u in units if u["paired_by"] == "unpaired"]
    print("\n2. pairing")
    print(f"  pairs {rate(len(pairs), len(units))} of all units; by label "
          f"{sum(u['paired_by'] == 'label' for u in pairs)}, by quote {sum(u['paired_by'] == 'quote' for u in pairs)}")
    for key, name in READERS:
        print(f"  unpaired rows of the {name}: {sum(u[f'outcome_{key}'] != '-' for u in alone)}")

    print("\n3. agreement on the pairs")
    same = {f: [u[f"{f}_openai_reader"] == u[f"{f}_google_reader"] for u in pairs] for f in ("outcome", "type")}
    for f in ("outcome", "type"):
        k = kappa([(u[f"{f}_openai_reader"], u[f"{f}_google_reader"]) for u in pairs])
        print(f"  {f}: {rate(sum(same[f]), len(pairs))}, Cohen's kappa {k:.4f}")
    both = [o and t for o, t in zip(same["outcome"], same["type"])]
    print(f"  both: {rate(sum(both), len(pairs))}")
    unresolved = [u for u, b in zip(pairs, both) if not b]
    print(f"  unresolved pairs {len(unresolved)} {dict(Counter(u['critic_family'] for u in unresolved))}: "
          f"type only {sum(o and not t for o, t in zip(same['outcome'], same['type']))}, "
          f"outcome only {sum(t and not o for o, t in zip(same['outcome'], same['type']))}, "
          f"both {sum(not o and not t for o, t in zip(same['outcome'], same['type']))}")

    print(f"\n4. 95% intervals, resampling the {len(crit)} critiques (added after v1.0)")
    groups = [[u for u in pairs if u["critique"] == c] for c in crit]    # in the order of units.tsv

    def kappa_of(us, f):
        try:
            return kappa([(u[f"{f}_openai_reader"], u[f"{f}_google_reader"]) for u in us])
        except ZeroDivisionError:              # one category only for both readers: not defined
            return None

    def draw(rng):
        us = [u for g in pick(groups, rng) for u in g]
        o, t = kappa_of(us, "outcome"), kappa_of(us, "type")
        return {"kappa of the outcome": o, "kappa of the type": t,
                "difference, outcome minus type": None if o is None or t is None else o - t}
    names = ["kappa of the outcome", "kappa of the type", "difference, outcome minus type"]
    for name, (lo, hi, bad) in intervals(draw, names).items():
        if lo is None:
            print(f"  {name}: no interval, more than {MAX_DISCARDED} resamples where it is not defined")
        else:
            print(f"  {name}: {two(lo)} to {two(hi)} ({bad} discarded)")


if __name__ == "__main__":
    main()
