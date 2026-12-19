"""Recount the numbers of the case study from its three public tables.

notes.tsv     one row per delivery note (157): date, period (before/after 2026-10-19), kind of work, system, and the
              merged counts. `missing` means no strong source was found for that count; it is never read as 0.
                escaped, untied          defects named in the 14 days after delivery; `untied` are those the record
                                         could not tie to one delivery
                stopped_low/_high        defects named before delivery (one note holds a range)
                stopped_note_line        of those, the ones recorded only at a line of the note itself
                stopped_by_*             who named them, as the two transcribers read it: the developer by hand, the
                                         reviewer agent, someone else or not known
                rounds, rounds_note_line new versions of the same delivery after the first, up to the release; and
                                         how many of them are recorded only at a line of the note itself
                developer_events, developer_note_line  the developer's corrections and decisions on the
                                         work; same split
                process_places, later_places places the search tool printed for the note in its two runs
                fable_* / opus_*         each model's items against the merged record: confirmed, rejected, missed
rounds.tsv    one row per round: the note, the version, and where it is recorded
launches.tsv  one row per launch (79): model, batch, duration in seconds, calls that opened a place, whether the
              launch was cut by a usage limit. `counted` is no for the pilot and for the two first runs whose
              orders were later replaced.

The tables hold no file names, no quotes and no places. The items behind the counts cite private chats and internal
letters and stay out; so the merge itself is not redone here.

The permutation tests are exact: every split of the notes between the two periods is counted (difference of means,
'after' minus 'before', two-sided). The study's own report used 10,000 random shuffles and corrected with Holm over a
family of 21 tests; the corrected values are in the case study, not here.

The 95% intervals were added after v1.0. For a difference of means the notes are resampled within each period, with
repetition, 10,000 times from a fixed seed, and the interval runs between the 2.5th and the 97.5th percentile. For
the sign test it is the exact (Clopper-Pearson) interval of the share. They are not corrected for the number of
tests, and on groups this small they are rough: percentile intervals tend to come out too narrow. Where an interval
and its test (uncorrected p against 0.05) do not say the same thing, both are printed and a line says so.

Usage: python3 recount.py        (standard library only)
"""
import csv
import itertools
import math
import os
import random
import statistics
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
SAME_MEDIUM = ("2026-10-01", "2026-10-18")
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


def num(v):
    return None if v == "missing" else int(v)


def exact_counts(a, b):
    """Exact two-sided permutation test on whole numbers: subsets of the 'after' size, counted by their sum."""
    pool = a + b
    n, nb, tot = len(pool), len(b), sum(pool)
    ways = [Counter() for _ in range(nb + 1)]
    ways[0][0] = 1
    for v in pool:
        for k in range(nb - 1, -1, -1):
            for s, c in list(ways[k].items()):
                ways[k + 1][s + v] += c
    assert sum(ways[nb].values()) == math.comb(n, nb)
    obs = Fraction(sum(b), nb) - Fraction(sum(a), len(a))
    hit = sum(c for s, c in ways[nb].items() if abs(Fraction(s, nb) - Fraction(tot - s, n - nb)) >= abs(obs))
    return float(obs), hit, math.comb(n, nb)


def exact_enum(a, b):
    """Exact two-sided permutation test by listing every split (used for the rates)."""
    pool = a + b
    n, nb, tot = len(pool), len(b), sum(pool)
    obs = sum(b) / nb - sum(a) / len(a)
    hit = 0
    for comb in itertools.combinations(pool, nb):
        s = sum(comb)
        if abs(s / nb - (tot - s) / (n - nb)) >= abs(obs) - 1e-12:
            hit += 1
    return obs, hit, math.comb(n, nb)


def show(label, a, b, test):
    def side(xs):
        return (f"n {len(xs)} sum {sum(xs):g} mean {statistics.mean(xs):.2f} median {statistics.median(xs):g} "
                f"notes with at least one {sum(1 for x in xs if x > 0)}")
    d, hit, splits = test(a, b)
    print(f"{label}\n    before: {side(a)}\n    after:  {side(b)}\n"
          f"    diff {d:+.3f} exact p {hit / splits:.6f} ({hit:,} of {splits:,} splits)")

    def draw(rng):
        ra = pick(a, rng)                    # first the notes of 'before', then those of 'after'
        rb = pick(b, rng)
        return {"diff": math.fsum(rb) / len(rb) - math.fsum(ra) / len(ra)}
    lo, hi, bad = intervals(draw, ["diff"])["diff"]
    # the rule fixed before any interval was computed: both are printed, and a disagreement is said, not settled
    agree = (lo > 0 or hi < 0) == (hit / splits < 0.05)
    print(f"    95% interval of the difference {two(lo)} to {two(hi)} (resampling the notes of each period; "
          f"{bad} discarded)" + ("" if agree else "\n    the interval leaves zero out and the test does not pass at "
                                 "0.05, or the other way round: they disagree"))


def two(x):
    return f"{round(x, 2) + 0.0:.2f}"


def exact_share(x, n, tail=0.025):
    """Clopper-Pearson interval of a share x of n, by bisection on the exact binomial tails."""
    def upper_tail(p):                       # P(X >= x)
        return math.fsum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(x, n + 1))

    def lower_tail(p):                       # P(X <= x)
        return math.fsum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(0, x + 1))

    def solve(f, rising):
        a, b = 0.0, 1.0
        for _ in range(200):
            m = (a + b) / 2
            if (f(m) < tail) == rising:
                a = m
            else:
                b = m
        return (a + b) / 2
    low = 0.0 if x == 0 else solve(upper_tail, True)
    high = 1.0 if x == n else solve(lower_tail, False)
    return low, high


def values(rows, col, minus=None, plus=None):
    out = []
    for r in rows:
        v = num(r[col])
        if v is None:
            continue
        if minus:
            v -= int(r[minus])
        if plus:
            v += int(r[plus])
        out.append(v)
    return out


def rates(rows, col, minus=None):
    out = []
    for r in rows:
        v = values([r], col, minus)
        d = int(r["process_places"])
        if v and d > 0:
            out.append(100 * v[0] / d)
    return out


def main():
    notes, rounds, launches = read("notes.tsv"), read("rounds.tsv"), read("launches.tsv")
    assert all((r["date"] < "2026-10-19") == (r["period"] == "before") for r in notes)
    per_note = Counter(r["note"] for r in rounds)
    assert all(num(r["rounds"]) in (None, per_note[r["note"]]) for r in notes), "rounds.tsv and notes.tsv disagree"

    print(f"notes {len(notes)}: before {sum(r['period'] == 'before' for r in notes)}, "
          f"after {sum(r['period'] == 'after' for r in notes)}; kinds {dict(Counter(r['kind'] for r in notes))}")
    fixes = [r for r in notes if r["kind"] == "fix"]
    k = [r for r in fixes if r["system"] == "production"]
    bef = [r for r in k if r["period"] == "before"]
    aft = [r for r in k if r["period"] == "after"]
    befsm = [r for r in bef if SAME_MEDIUM[0] <= r["date"] <= SAME_MEDIUM[1]]
    print(f"\n1. fixes {len(fixes)}; fixes on the production system only {len(k)}: before {len(bef)} "
          f"(rounds missing on {sum(num(r['rounds']) is None for r in bef)}), after {len(aft)} "
          f"(missing on {sum(num(r['rounds']) is None for r in aft)}); before, dated "
          f"{SAME_MEDIUM[0]}..{SAME_MEDIUM[1]} (same medium): {len(befsm)}")

    print("\n2. rounds, fixes on the production system, main comparison (cut 2026-10-19)")
    show("  with the note-line rounds", values(bef, "rounds"), values(aft, "rounds"), exact_counts)
    show("  without the rounds recorded only at a line of the note",
         values(bef, "rounds", "rounds_note_line"), values(aft, "rounds", "rounds_note_line"), exact_counts)

    print("\n3. the same, same medium only (the 'before' notes of 2026-10-01..10-18 against the 'after')")
    show("  with the note-line rounds", values(befsm, "rounds"), values(aft, "rounds"), exact_counts)
    show("  without", values(befsm, "rounds", "rounds_note_line"), values(aft, "rounds", "rounds_note_line"),
         exact_counts)
    print("  rounds per 100 places printed by the search (a note with no printed place has no rate)")
    show("  rate, with", rates(befsm, "rounds"), rates(aft, "rounds"), exact_enum)
    show("  rate, without", rates(befsm, "rounds", "rounds_note_line"), rates(aft, "rounds", "rounds_note_line"),
         exact_enum)

    print("\n4. where the rounds of those fixes are recorded")
    for label, rs in (("before", bef), ("after", aft)):
        ids = {r["note"] for r in rs}
        c = Counter(r["where"] for r in rounds if r["note"] in ids)
        print(f"  {label}: {sum(c.values())} rounds; {dict(sorted(c.items(), key=lambda x: -x[1]))}")

    print("\n5. defects found in the 14 days after delivery, fixes on the production system")
    show("  escaped", values(bef, "escaped"), values(aft, "escaped"), exact_counts)
    show("  escaped + untied", values(bef, "escaped", plus="untied"), values(aft, "escaped", plus="untied"),
         exact_counts)

    print("\n6. defects stopped before delivery, fixes on the production system (lower end of the range;"
          "\n   the range is not in a fix)")
    assert all(r["stopped_low"] == r["stopped_high"] for r in k)
    show("  with", values(bef, "stopped_low"), values(aft, "stopped_low"), exact_counts)
    show("  without those recorded only at a line of the note", values(bef, "stopped_low", "stopped_note_line"),
         values(aft, "stopped_low", "stopped_note_line"), exact_counts)

    print("\n7. who named the defects stopped before delivery (a description, no test)")
    for label, rs in (("all notes", notes), ("fixes on the production system", k)):
        for side in ("before", "after"):
            sel = [r for r in rs if r["period"] == side]
            dev, rev, oth = (sum(int(r[c]) for r in sel) for c in
                             ("stopped_by_developer", "stopped_by_reviewer", "stopped_by_other"))
            print(f"  {label}, {side}: {dev + rev + oth} stopped; by the developer by hand {dev}, "
                  f"by the reviewer agent {rev}, other or not known {oth}")

    print("\n8. Opus against Fable, against the merged record")
    tot = {m: [sum(int(r[f"{m}_{x}"]) for r in notes) for x in ("confirmed", "rejected", "missed")]
           for m in ("fable", "opus")}
    print(f"  confirmed / rejected / missed: Fable {' / '.join(map(str, tot['fable']))}; "
          f"Opus {' / '.join(map(str, tot['opus']))}")
    rng = [r["note"] for r in notes if r["stopped_low"] != r["stopped_high"]]
    print(f"  (the note with a range, {rng}, is counted at its lower end)")
    more_o = sum(int(r["opus_missed"]) > int(r["fable_missed"]) for r in notes)
    more_f = sum(int(r["opus_missed"]) < int(r["fable_missed"]) for r in notes)
    n, low = more_o + more_f, min(more_o, more_f)
    p = min(1.0, 2 * sum(math.comb(n, j) for j in range(low + 1)) / 2 ** n)
    print(f"  missed, per note: Opus misses more on {more_o}, Fable on {more_f}, the same on {len(notes) - n}; "
          f"exact two-sided sign test n {n} p {p:.2e}")
    lo, hi = exact_share(more_o, n)
    print(f"  share of those {n} notes where Opus misses more: {100 * more_o / n:.0f}%, exact 95% interval "
          f"{100 * lo:.0f}% to {100 * hi:.0f}% (Clopper-Pearson)")

    print("\n9. Opus against Fable: time and calls")
    mmss = lambda s: f"{s // 60}m{s % 60:02d}s"
    for m in ("fable", "opus"):
        mine = [l for l in launches if l["model"] == m]
        cnt = [l for l in mine if l["counted"] == "yes"]
        print(f"  {m}: launches {len(mine)}, counted {len(cnt)}; time on the counted launches "
              f"{mmss(sum(int(l['seconds']) for l in cnt))}; `open` calls there "
              f"{sum(int(l['open_calls']) for l in cnt if l['open_calls'].isdigit())}; "
              f"time with the two replaced first runs "
              f"{mmss(sum(int(l['seconds']) for l in mine if l['batch'] != 'P'))}; "
              f"launches cut by a usage limit {sum(l['cut'] == 'yes' for l in mine)}")
    t = {m: Counter() for m in ("fable", "opus")}
    for l in launches:
        if l["counted"] == "yes":
            t[l["model"]][l["batch"][:3]] += int(l["seconds"])
    batches = sorted(t["fable"])
    print(f"  batches {len(batches)}; Opus took less time on {sum(t['opus'][b] < t['fable'][b] for b in batches)}")
    pilot = [(l["model"], mmss(int(l["seconds"]))) for l in launches if l["batch"] == "P"]
    print(f"  the pilot (not counted): {pilot}")

    print("\n10. the other comparisons, described: notes with a value and means, before -> after"
          "\n    (same medium: 'before' notes of 2026-10-01..10-18 with a value)")
    for label, rs in (("fix, all systems", fixes), ("build", [r for r in notes if r["kind"] == "build"]),
                      ("change", [r for r in notes if r["kind"] == "change"])):
        b4 = [r for r in rs if r["period"] == "before"]
        af = [r for r in rs if r["period"] == "after"]
        sm = [r for r in b4 if SAME_MEDIUM[0] <= r["date"] <= SAME_MEDIUM[1]]
        for name, col, minus, plus in (("rounds", "rounds", None, None),
                                       ("rounds without note-line", "rounds", "rounds_note_line", None),
                                       ("stopped, lower end", "stopped_low", None, None),
                                       ("stopped, upper end", "stopped_high", None, None),
                                       ("escaped", "escaped", None, None),
                                       ("escaped + untied", "escaped", None, "untied")):
            x, y = values(b4, col, minus, plus), values(af, col, minus, plus)
            print(f"  {label}, {name}: {len(x)} / {len(y)} notes, mean {statistics.mean(x):.2f} -> "
                  f"{statistics.mean(y):.2f}; same medium {len(values(sm, col, minus, plus))}")


if __name__ == "__main__":
    main()
