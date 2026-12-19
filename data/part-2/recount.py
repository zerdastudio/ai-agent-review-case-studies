"""Recount the numbers in the case study's Results from the three public tables.

letters.tsv       one row per review letter: letter, date, verdict
defects.tsv       one row per defect: the two readers' outcome, weight, kind and days to closing; seen_by says whether
                  both readers saw it or only one; same_closing says whether both readers close it with the same letter
third_reader.tsv  the 64 defects given to the third reader, with its outcome

The tables hold no file names and no quotes. The pairing of the two readers' defects (which needs the letters' text)
is already done in defects.tsv and is not redone here. The 24 letters left out of the selection, and the four
same-label defects the pairing left unpaired, are facts of the selection and of the pairing: they are not in the
tables.

The 95% intervals were added after v1.0. The 529 letters are resampled with repetition, 10,000 times from a fixed
seed, each with all its defects, and the interval runs between the 2.5th and the 97.5th percentile. Defects of one
letter are not independent of each other, so the letter is what is resampled. Percentile intervals tend to come out
too narrow.

Usage: python3 recount.py        (standard library only)
"""
import csv
import os
import random
import statistics
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OUTCOMES = ["fixed", "unfounded", "accepted", "superseded", "unresolved"]
STOP = {"does_not_pass", "mixed"}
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


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(v) / n) * (b.count(v) / n) for v in set(a) | set(b))
    return po, (po - pe) / (1 - pe)


def pct(x, y):
    return f"{x} of {y} ({100 * x / y:.0f}%)"


def exact_kappa(a, b):
    """Cohen's kappa, the formula of kappa() on whole counts: None where it is not defined."""
    n, same = len(a), sum(x == y for x, y in zip(a, b))
    left, right = Counter(a), Counter(b)
    chance = sum(c * right[v] for v, c in left.items())
    return None if n == 0 or chance == n * n else (n * same - chance) / (n * n - chance)


def two(x):
    return f"{round(x, 2) + 0.0:.2f}"


def main():
    letters = {r["letter"]: r for r in read("letters.tsv")}
    defects = read("defects.tsv")
    third = read("third_reader.tsv")
    pairs = [d for d in defects if d["seen_by"] == "both"]
    agreed = [d for d in pairs if d["outcome_A"] == d["outcome_B"]]

    print("== letters")
    dates = sorted(r["date"] for r in letters.values())
    print(f"   {len(letters)} letters, {dates[0]} to {dates[-1]}")
    for v, n in Counter(r["verdict"] for r in letters.values()).most_common():
        print(f"   {v}: {n}")

    print("\n== defects")
    na = sum(1 for d in defects if d["seen_by"] in ("both", "A"))
    nb = sum(1 for d in defects if d["seen_by"] in ("both", "B"))
    only = Counter(d["seen_by"] for d in defects if d["seen_by"] != "both")
    print(f"   reader A {na}, reader B {nb}, together {len(defects)}; seen by both {len(pairs)};"
          f" one reader only: A {only['A']}, B {only['B']}")
    print(f"   agreement on the defects (pairs over the union): {len(pairs) / len(defects):.3f}")

    print("\n== outcome, on the pairs")
    po, k = kappa([d["outcome_A"] for d in pairs], [d["outcome_B"] for d in pairs])
    print(f"   agreement {po:.3f}, Cohen's kappa {k:.2f}")
    c = Counter(d["outcome_A"] for d in agreed)
    for o in OUTCOMES:
        print(f"   {o}: {c[o]}")
    print(f"   together (agreed): {len(agreed)}; the two readers disagree: {len(pairs) - len(agreed)}")
    print(f"   fixed: {pct(c['fixed'], len(agreed))}")
    for (x, y), n in Counter(tuple(sorted((d["outcome_A"], d["outcome_B"]))) for d in pairs
                             if d["outcome_A"] != d["outcome_B"]).most_common():
        print(f"      {x} / {y}: {n}")

    print("\n== letters that stop the delivery and the others")
    for name, test in (("stop the delivery", lambda v: v in STOP), ("all the others", lambda v: v not in STOP)):
        group = {k for k, r in letters.items() if test(r["verdict"])}
        gp = [d for d in pairs if d["letter"] in group]
        ga = [d for d in gp if d["outcome_A"] == d["outcome_B"]]
        oc = Counter(d["outcome_A"] for d in ga)
        print(f"   {name}: letters {len(group)}, with a defect (pair) {len({d['letter'] for d in gp})},"
              f" defects (pairs) {len(gp)}, agreed {len(ga)}:",
              ", ".join(f"{o} {oc[o]}" for o in ("fixed", "accepted", "unfounded", "unresolved")),
              f"| unresolved share {100 * oc['unresolved'] / len(ga):.0f}%")
    other = [d for d in pairs if letters[d["letter"]]["verdict"] not in STOP]
    print(f"   defects in letters that did not stop the delivery: {pct(len(other), len(pairs))};"
          f" by verdict: {dict(Counter(letters[d['letter']]['verdict'] for d in other))}")

    print("\n== weight and kind, on the pairs")
    for field in ("weight", "kind"):
        a, b = [d[field + "_A"] for d in pairs], [d[field + "_B"] for d in pairs]
        po, k = kappa(a, b)
        same = [d for d in pairs if d[field + "_A"] == d[field + "_B"]]
        print(f"   {field}: agreement {po:.3f}, kappa {k:.2f}; agreed {len(same)}:",
              dict(Counter(d[field + "_A"] for d in same).most_common()))
    blocking = [d for d in pairs if d["weight_A"] == d["weight_B"] == "blocking"]
    stop = sum(1 for d in blocking if letters[d["letter"]]["verdict"] in STOP)
    print(f"   blocking (both readers): {len(blocking)}; in letters that stop the delivery {stop},"
          f" in the others {len(blocking) - stop}")

    print("\n== days to closing, fixed for both readers with the same closing letter")
    fixed = [d for d in pairs if d["outcome_A"] == d["outcome_B"] == "fixed"]
    days = [int(d["days_A"]) for d in fixed if d["same_closing"] == "yes"]
    print(f"   {len(days)} defects: same day {pct(sum(1 for x in days if x == 0), len(days))},"
          f" median {statistics.median(days)}, max {max(days)};"
          f" fixed for both but closed by different letters: {sum(1 for d in fixed if d['same_closing'] == 'no')}")

    print("\n== third reader")
    by_id = {d["defect"]: d for d in defects}
    print(f"   items: {len(third)};", dict(Counter(t["group"] for t in third)))
    result = Counter()
    settled = Counter()
    for t in third:
        d, o = by_id[t["defect"]], t["outcome_third"]
        a, b = d["outcome_A"], d["outcome_B"]
        if t["group"] == "readers_disagree":
            if o in (a, b):
                result["disagree: settled two against one"] += 1
                settled[o] += 1
            else:
                result[f"disagree: stays disputed (third: {o})"] += 1
        elif t["group"] == "both_accepted_or_unfounded":
            result[f"both {a}: " + ("all three agree" if o == a else f"two against one (third: {o})")] += 1
        else:
            one = a if a != "-" else b
            result[f"one reader {one}: " + ("same for both readings" if o == one else f"third: {o}")] += 1
    for key, n in sorted(result.items()):
        print(f"   {key}: {n}")
    print("   settled two against one, by outcome:", dict(sorted(settled.items())))

    print(f"\n== 95% intervals, resampling the {len(letters)} letters (added after v1.0)")
    of_letter = {k: [] for k in letters}                     # the letters in the order of letters.tsv
    for d in pairs:
        of_letter[d["letter"]].append((d["outcome_A"], d["outcome_B"], d["weight_A"], d["weight_B"], d["kind_A"],
                                       d["kind_B"], letters[d["letter"]]["verdict"] not in STOP))
    groups = list(of_letter.values())

    def measure(rows):
        oa, ob, wa, wb, ka, kb, free = zip(*rows) if rows else ((),) * 7
        agreed_o = [x for x, y in zip(oa, ob) if x == y]
        return {"kappa of the outcome": exact_kappa(oa, ob), "kappa of the weight": exact_kappa(wa, wb),
                "kappa of the kind": exact_kappa(ka, kb),
                "fixed, of the defects with an agreed outcome":
                    agreed_o.count("fixed") / len(agreed_o) if agreed_o else None,
                "defects in letters that did not stop the delivery": sum(free) / len(free) if free else None}
    whole = measure([r for g in groups for r in g])
    for field in ("outcome", "weight", "kind"):                # the same numbers as printed above
        printed = kappa([d[field + "_A"] for d in pairs], [d[field + "_B"] for d in pairs])[1]
        assert abs(whole[f"kappa of the {field}"] - printed) < 1e-9
    found = intervals(lambda rng: measure([r for g in pick(groups, rng) for r in g]), list(whole))
    for name, (lo, hi, bad) in found.items():
        if lo is None:
            print(f"   {name}: no interval, more than {MAX_DISCARDED} resamples where it is not defined")
        elif name.startswith("kappa"):
            print(f"   {name}: {two(lo)} to {two(hi)} ({bad} discarded)")
        else:
            print(f"   {name}: {100 * lo:.0f}% to {100 * hi:.0f}% ({bad} discarded)")


if __name__ == "__main__":
    main()
