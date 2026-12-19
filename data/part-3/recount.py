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

Usage: python3 recount.py        (standard library only)
"""
import csv
import os
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
READERS = (("openai_reader", "OpenAI-family reader"), ("google_reader", "Google-family reader"))


def kappa(pairs):
    n = len(pairs)
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    observed = Fraction(sum(a == b for a, b in pairs), n)
    expected = Fraction(sum(c * right[v] for v, c in left.items()), n * n)
    return float((observed - expected) / (1 - expected))


def rate(x, y):
    return f"{x}/{y} ({100 * x / y:.1f}%)"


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


if __name__ == "__main__":
    main()
