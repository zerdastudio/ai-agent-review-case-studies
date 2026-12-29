"""Recount the numbers of case 6 from its public tables.

runs.tsv      one row per launch of a reviewer (48).
                run, pair      the name of the launch; the pair is the first review it belongs to (1 to 15)
                role           first (the review that is read again), claude or codex (who reads it again)
                launch         1, or 2 for the one new launch of a Codex that its provider's filter stopped
                model          the model asked for
                end            whole, cut (by the time limit) or stopped (by the filter)
                seconds        wall-clock time

cases.tsv     one row per case and defect: 398 cases; three show two defects, and have two rows.
                run, file      the case, in cases/part-6/<run>/
                defect         the defect it shows: a group of cases with the same mechanism (defects.tsv)
                exit_*         how it ends on two versions of the library: 1 what it shows is there, 0 it is not,
                               error a traceback of the case itself (no verdict)

words.tsv     what a second reader said of each case of its first review: keep (a defect) or drop (not one).
defects.tsv   the 50 candidate defects, and what each is.
votes.tsv     the votes of the two judges, three sessions each: a judge accepts a defect with at least two yes.
false_claims.tsv  the votes on four behaviours that the README states openly, mixed in to test the judges.
readings.tsv  three more readings, made after the count, of the 42 defects that a judge accepts: yes or no.
                first          the maintainer of the library, who had seen the votes
                second         the same, after reading its 14 no again: five became yes
                blind          three new agents, 14 defects each, without votes, authors or earlier verdicts
                in_2_0_5       what version 2.0.5 does about it: cured, warning (a line in the log, same behaviour),
                               words (README, docstring or message), left
                why            the maintainer's reason: of the second reading for the 14 read again, of the first for
                               the others

blind_quotes.tsv  the sentences of the library that the blind reading rests on, 61, with file and line in 2.0.4; how
                sure the reader was, and the point of the rule (blind_rule.md) that decided a yes.

What counts: the accepted defects that a second reader adds to the first review of its pair. The rule, written before
any review was opened: a two-sided exact test on the 15 differences, codex minus claude, trying every sign; one reader
"adds more" at p of 0.05 or less. Sections 1 to 5 follow the plan, but for the lines that begin with "afterwards"
(question 1 without the pairs whose first Codex was stopped), which were not in the design; 6 came after the count.
The tables cannot recount why a case belongs to a defect, nor why a judge voted as it did.

Usage: python3 recount.py        (standard library only)
"""
import csv
import os
from array import array
from collections import Counter
from itertools import combinations
from statistics import mean, median

HERE = os.path.dirname(os.path.abspath(__file__))
KIMI, GEMINI = "k3.1-pro", "gemini-helium-high"
QUESTIONS = (("1. one launch each", 1, False), ("2. a stopped Codex launched again", 2, False),
             ("   the guard: only the last launch of Codex", 2, True))


def table(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


RUNS, CASES, WORDS = table("runs.tsv"), table("cases.tsv"), table("words.tsv")
READINGS = {r["defect"]: r for r in table("readings.tsv")}
SURE = {r["defect"]: r["sure"] for r in table("blind_quotes.tsv")}
RUN = {(int(r["pair"]), r["role"], int(r["launch"])): r["run"] for r in RUNS}
FOUND = {r["run"]: {c["defect"] for c in CASES if c["run"] == r["run"]} for r in RUNS}
ROLE = {r["run"]: r["role"] for r in RUNS}
ALL = {r["defect"] for r in table("defects.tsv")}
PAIRS = range(1, 16)
YES = Counter((v["judge"], v["defect"]) for v in table("votes.tsv") if v["vote"] == "yes")
OK = {j: {d for d in ALL if YES[j, d] >= 2} for j in (KIMI, GEMINI)}


def share(x):
    """The part of all the signs of the whole numbers `x` whose sum is at least as far from 0 as theirs. Exact."""
    size, ways = [abs(v) for v in x], 1          # `ways`: 32 bits for each sum, how many choices of signs give it
    for v in size:
        ways += ways << (32 * v)
    total = sum(size)
    count = array("I", ways.to_bytes(4 * (total + 1), "little"))
    far = abs(sum(x))                            # with the positive ones adding to t, the sum is 2t - total
    return sum(n for t, n in enumerate(count) if abs(2 * t - total) >= far) / 2 ** len(size)


def interval(d):
    """The mean differences that the same test does not exclude, in steps of 0.05 (whole numbers of twentieths here)."""
    def kept(m):
        return share([20 * v - m for v in d]) > 0.05
    lo, hi = 20 * (min(d) - 1), 20 * (max(d) + 1)
    return next(m for m in range(lo, hi + 1) if kept(m)) / 20, next(m for m in range(hi, lo - 1, -1) if kept(m)) / 20


def added(ok, pair, role, launches=1, last=False):
    runs = [RUN[pair, role, k] for k in range(1, launches + 1) if (pair, role, k) in RUN]
    found = set().union(*(FOUND[r] for r in (runs[-1:] if last else runs)))
    return len((found & ok) - FOUND[RUN[pair, "first", 1]])


def differences(ok, launches, last):
    return [added(ok, p, "codex", launches, last) - added(ok, p, "claude") for p in PAIRS]


def words(d):
    if share(d) > 0.05:
        return "no difference shown"
    return "a second Codex adds more" if sum(d) > 0 else "a second Claude adds more"


def questions(ok):
    for name, launches, last in QUESTIONS:
        d = differences(ok, launches, last)
        c, x = (mean(added(ok, p, *how) for p in PAIRS) for how in (("claude",), ("codex", launches, last)))
        lo, hi = interval(d)
        print(f"  {name}: Claude adds {c:.2f}, Codex {x:.2f}; Codex minus Claude {mean(d):+.2f}, "
              f"from {lo:+.2f} to {hi:+.2f}, p={share(d):.4f}: {words(d)}")
        print(f"      by pair: {' '.join(f'{v:+d}' for v in d)}  (Codex ahead {sum(v > 0 for v in d)}, Claude ahead "
              f"{sum(v < 0 for v in d)}, equal {d.count(0)})")


def without_stopped(ok):
    """Question 1 on the pairs whose first Codex was not stopped by the filter. Not in the plan: a later look."""
    stopped = {int(r["pair"]) for r in RUNS if r["end"] == "stopped"}
    d = [v for p, v in zip(PAIRS, differences(ok, 1, False)) if p not in stopped]
    print(f"  afterwards: question 1 without the {len(stopped)} pairs whose first Codex was stopped: {mean(d):+.2f}, "
          f"p={share(d):.4f}: {words(d)}")


def sensitivity(true, rest):
    """How easily the words of a later reading's count change. `rest`: the defects that no judge accepts, not read."""
    without_stopped(true)
    for name, launches, last in QUESTIONS[:2]:
        now = words(differences(true, launches, last))
        flips = {d: words(differences(true ^ {d}, launches, last)) for d in sorted(READINGS)}
        flips = {d: w for d, w in flips.items() if w != now}
        print(f"  {name}: one verdict of the 42 changed is enough for {len(flips)} of them")
        for w in sorted(set(flips.values())):
            print(f"      {w}: {', '.join(d for d in flips if flips[d] == w)}")
        ways = Counter(words(differences(true | set(more), launches, last))
                       for n in range(len(rest) + 1) for more in combinations(rest, n))
        print(f"      every way to judge the 8 that no judge accepts: {dict(ways)}")


def main():
    files = {(c["run"], c["file"]) for c in CASES}
    print(f"1. the launches ({len(RUNS)}) and their cases ({len(files)}, {len(CASES)} rows)")
    for role in ("first", "claude", "codex"):
        rs = [r for r in RUNS if r["role"] == role]
        t = [float(r["seconds"]) for r in rs if r["launch"] == "1"]
        print(f"  {role:6s} {len(rs)} launches of {rs[0]['model']}: {dict(Counter(r['end'] for r in rs))}; cases "
              f"{sum(ROLE[r] == role for r, _ in files)}; median of the first launches {median(t):.0f} s, "
              f"from {min(t):.0f} to {max(t):.0f}")
    for v in ("exit_2_0_4", "exit_2_0_5"):
        print(f"  {v}: {dict(sorted(Counter({(c['run'], c['file']): c[v] for c in CASES}.values()).items()))}")
    print("  stopped by the filter: "
          + ", ".join(f"{r['run']} after {r['seconds']} s" for r in RUNS if r["end"] == "stopped"))

    print("2. the judges")
    for j, ok in OK.items():
        no = Counter(v["vote"] for v in table("false_claims.tsv") if v["judge"] == j)
        print(f"  {j}: accepts {len(ok)} of {len(ALL)} defects; votes on the four false claims: {dict(no)}")
    both, either = OK[KIMI] & OK[GEMINI], OK[KIMI] | OK[GEMINI]
    print(f"  both {len(both)}, only {KIMI} {len(OK[KIMI] - OK[GEMINI])}, only {GEMINI} {len(OK[GEMINI] - OK[KIMI])}, "
          f"neither {len(ALL - either)}: {', '.join(sorted(ALL - either))}")

    print("3. the count: accepted defects that a second reader adds to the first review of its pair")
    for name, ok in ((f"{KIMI}, the judge of the verdict", OK[KIMI]), (f"{GEMINI}, beside it", OK[GEMINI]),
                     ("every defect accepted, beside it", ALL)):
        codex = [r for r in RUNS if r["role"] == "codex"]
        stopped = [len(FOUND[r["run"]] & ok) for r in codex if r["end"] == "stopped"]
        others = [len(FOUND[r["run"]] & ok) for r in codex if r["end"] != "stopped"]
        print(f" {name}: the first review alone has {mean(len(FOUND[RUN[p, 'first', 1]] & ok) for p in PAIRS):.2f}; "
              f"a launch of Codex {mean(stopped):.2f} when stopped ({len(stopped)}), "
              f"{mean(others):.2f} when not ({len(others)})")
        questions(ok)
        without_stopped(ok)

    print("4. beside the count, first launches")
    for j, ok in OK.items():
        for role in ("claude", "codex"):
            mine = {RUN[p, role, 1] for p in PAIRS}
            total = sum(added(ok, p, role) for p in PAIRS)
            own = [c for c in CASES if c["run"] in mine]
            of = {}
            for c in CASES:
                of.setdefault((c["run"], c["file"]), []).append(c["defect"] in ok)
            said = [(w["word"], good) for w in WORDS if w["run"] in mine for good in of[w["first_review"], w["file"]]]
            silent = sum(c["run"] == RUN[p, "first", 1] for c in CASES for p in PAIRS) - len(said)
            print(f"  {j}, {role}: defects added {total}; own rows that are no defect "
                  f"{sum(c['defect'] not in ok for c in own)} of {len(own)}; of the first reviews' rows it dropped "
                  f"{said.count(('drop', False))} of {sum(not g for _, g in said)} that are no defect, and "
                  f"{said.count(('drop', True))} of {sum(g for _, g in said)} that are one; "
                  f"rows without a word {silent}")
        more = sum(added(ok, p, "codex", 2) for p in PAIRS)
        rows = [c for c in CASES if ROLE[c["run"]] == "codex"]
        print(f"  {j}, codex with the new launches: defects added {more}; own rows that are no defect "
              f"{sum(c['defect'] not in ok for c in rows)} of {len(rows)}")

    print("5. who finds what")
    for j, ok in OK.items():
        new = {r: set().union(*((FOUND[RUN[p, r, 1]] & ok) - FOUND[RUN[p, "first", 1]] for p in PAIRS))
               for r in ("claude", "codex")}
        print(f"  {j}, first launches: added only by Claude {len(new['claude'] - new['codex'])}, "
              f"only by Codex {len(new['codex'] - new['claude'])}")
        claude = set().union(*(FOUND[r] for r in FOUND if ROLE[r] != "codex")) & ok
        codex = set().union(*(FOUND[r] for r in FOUND if ROLE[r] == "codex")) & ok
        print(f"  {j}: never in the 30 runs of Claude {len(codex - claude)}: {', '.join(sorted(codex - claude))}")
        print(f"  {j}: never in the 18 launches of Codex {len(claude - codex)}: {', '.join(sorted(claude - codex))}")

    print("6. afterwards: three more readings of the 42 defects that a judge accepts; none of them is the result")
    assert set(READINGS) == either
    print(f"  what 2.0.5 does about the 42: {dict(Counter(r['in_2_0_5'] for r in READINGS.values()))}")
    yes = {k: {d for d, r in READINGS.items() if r[k] == "yes"} for k in ("first", "second", "blind")}
    left = {d for d, r in READINGS.items() if r["in_2_0_5"] == "left"}
    later = left & (yes["second"] | yes["blind"])
    print(f"  of the {len(left)} left: yes in the first reading {len(left & yes['first'])}, in at least one later "
          f"reading {len(later)}: {', '.join(sorted(later))}")
    for a, b in combinations(yes, 2):
        chance = (len(yes[a]) * len(yes[b]) + (42 - len(yes[a])) * (42 - len(yes[b]))) / 42
        print(f"  {a} and {b} agree on {42 - len(yes[a] ^ yes[b])} of 42; with the same number of yes placed at "
              f"random, {chance:.1f}")
    print(f"  all three agree on {sum(len({r[k] for k in yes}) == 1 for r in READINGS.values())}, "
          f"{len(yes['first'] & yes['second'] & yes['blind'])} of them yes")
    print(f"  the blind readers were sure on {list(SURE.values()).count('sure')} of {len(SURE)}")
    for name, launches in (("first launches", 1), ("with the new launches", 2)):
        new = {r: set() for r in ("claude", "codex")}
        for p, r, k in RUN:
            if r != "first" and k <= launches:
                new[r] |= (FOUND[RUN[p, r, k]] & either) - FOUND[RUN[p, "first", 1]]
        for who, group in (("only by a Claude", new["claude"] - new["codex"]),
                           ("only by a Codex", new["codex"] - new["claude"]),
                           ("by both", new["claude"] & new["codex"])):
            print(f"  added {who}, {name}: {len(group)}; yes in the three readings "
                  f"{', '.join(str(len(group & v)) for v in yes.values())}")
    for k, true in yes.items():
        print(f" {k} reading: yes to {len(true)} of 42; {len(true & both)} of the {len(both)} that both judges accept, "
              f"{len(true - both)} of the {len(either - both)} that one accepts")
        questions(true)
        sensitivity(true, sorted(ALL - either))


if __name__ == "__main__":
    main()
