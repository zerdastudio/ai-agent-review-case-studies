"""Recount the numbers of case 5 from its public tables.

runs.tsv      one row per run, in the order they ran.
                model, form    form: plain (the loop as it was) or lever (the same loop, with the rule that stops it)
                replica        1 to 3, inside its model and form
                seconds        wall-clock time of the run
                calls          calls of the loop in the run's one session
                cost_after_each_call  the cost the command-line tool declares after each call: a running total
                cost_usd       the last of them: the run's cost, equivalent to the API's prices, not an invoice
                tokens_*       the session's tokens at the same last reading, the subagent's not included
                subagent       whether a subagent on a smaller model fetched web pages for the run
                lever_fired    whether the stopping rule ever stopped the loop (n/a on the plain form)
                diff_sha256    the fingerprint of what the run left

cases.tsv     one row per failing case the runs wrote (205).
                number         the case's number inside its run
                defect         the defect it proves (D01..D37), or not_confirmed
                file           the case, in cases/part-5/run-NN/
                exit_*         how it ends on the code the runs read, on the public v2.1.0, and on the release: 1 the
                               defect is there, 0 it is not, error a traceback (no verdict), timeout over 60 seconds

defects.tsv   one row per distinct defect: whether the release cures it or leaves it open, and what it is.

free_model.tsv  the model declared free whose provider bills it: requests sent out of 100, and dollars spent on a cap
              of $0.10, on five versions of the code; requests in_a_row, or one and then 99 together.

The rule for the lever was written before the first run; section 4 applies it. Section 5 was thought of after the runs.
The tables cannot recount why a case counts for a defect: that is in the cases (cases/part-5/).

Usage: python3 recount.py        (standard library only)
"""
import csv
import os
from collections import Counter
from itertools import combinations

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = ("Sonnet 5.6", "Opus 5.6", "Sonnet 5.5", "Opus 5.5")


def table(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def mean(xs):
    return sum(xs) / len(xs)


RUNS, CASES, DEFECTS = table("runs.tsv"), table("cases.tsv"), table("defects.tsv")
COST = {r["run"]: float(r["cost_usd"]) for r in RUNS}
FOUND = {r["run"]: {c["defect"] for c in CASES if c["run"] == r["run"] and c["defect"] != "not_confirmed"} for r in RUNS}


def side(model, form):
    return [r["run"] for r in RUNS if r["model"] == model and r["form"] == form]


def union(runs):
    return set().union(*(FOUND[r] for r in runs))


def rule(plain, lever, fired):
    """The rule as written before the runs. Returns the verdict and what it rests on."""
    twice = {d for d in union(plain) if sum(d in FOUND[r] for r in plain) >= 2}
    lost = sorted(twice - union(lever))
    n_plain, n_lever = mean([len(FOUND[r]) for r in plain]), mean([len(FOUND[r]) for r in lever])
    cheaper = mean([COST[r] for r in lever]) <= 0.80 * mean([COST[r] for r in plain])
    same_findings = not lost and n_lever >= n_plain - 0.5
    if not same_findings:
        verdict = "does not hold"
    elif cheaper:
        verdict = "holds"
    else:
        verdict = "changes nothing" if fired <= 1 else "no verdict"
    return verdict, twice, lost, n_plain, n_lever, cheaper


def main():
    print(f"1. the runs ({len(RUNS)})")
    for r in RUNS:
        n = sum(c["run"] == r["run"] for c in CASES)
        print(f"  run {r['run']:>2}: {r['model']} {r['form']:5s} {r['replica']}  {float(r['seconds']):5.1f} s  calls {r['calls']}  "
              f"{COST[r['run']]:.4f} USD  cases {n:2d}  confirmed defects {len(FOUND[r['run']]):2d}")
    secs = [float(r["seconds"]) for r in RUNS]
    print(f"  cost of the {len(RUNS)} runs {sum(COST.values()):.4f} USD = {sum(COST.values()):.2f}; "
          f"{min(secs):.1f} to {max(secs):.1f} s; runs with a subagent: "
          + ", ".join(r["run"] for r in RUNS if r["subagent"] == "yes"))

    confirmed = [c for c in CASES if c["defect"] != "not_confirmed"]
    print(f"\n2. the cases ({len(CASES)})")
    print(f"  confirmed {len(confirmed)}, not confirmed {len(CASES) - len(confirmed)}")
    for col, name in (("exit_reviewed", "the code the runs read"), ("exit_2_1_0", "v2.1.0"), ("exit_release", "the release")):
        n = Counter(c[col] for c in CASES)
        print(f"  on {name}: " + ", ".join(f"{k}: {n[k]}" for k in sorted(n)))
    state = {d["defect"]: d["in_release"] for d in DEFECTS}
    for s in ("cured", "open"):
        n = Counter(c["exit_release"] for c in confirmed if state[c["defect"]] == s)
        print(f"  on the release, cases of the defects {s}: " + ", ".join(f"exit {k}: {n[k]}" for k in sorted(n)))

    print(f"\n3. the defects ({len(DEFECTS)}): cured {sum(v == 'cured' for v in state.values())}, "
          f"open {sum(v == 'open' for v in state.values())}")
    hits = {d["defect"]: [r for r in FOUND if d["defect"] in FOUND[r]] for d in DEFECTS}
    for d in DEFECTS:
        print(f"  {d['defect']} {d['in_release']:5s} in {len(hits[d['defect']]):2d} of {len(RUNS)} runs: {d['what']}")
    print(f"  found by one run alone: {sum(len(h) == 1 for h in hits.values())}; "
          f"most runs that found the same defect: {max(map(len, hits.values()))} of {len(RUNS)}")
    on210 = {d: {c["exit_2_1_0"] for c in confirmed if c["defect"] == d} for d in hits}
    print(f"  with at least one case that exits 1 on v2.1.0: {sum('1' in v for v in on210.values())}; "
          f"without: {', '.join(d for d, v in on210.items() if '1' not in v) or 'none'}")

    print("\n4. the lever, by the rule written before the runs")
    for m in MODELS[:2]:
        plain, lever = side(m, "plain"), side(m, "lever")
        fired = sum(r["lever_fired"] == "yes" for r in RUNS if r["run"] in lever)
        verdict, twice, lost, a, b, cheaper = rule(plain, lever, fired)
        ca, cb = mean([COST[r] for r in plain]), mean([COST[r] for r in lever])
        print(f"  {m}: {verdict}")
        print(f"    the lever fired in {fired} of {len(lever)} runs")
        print(f"    mean cost: plain {ca:.4f}, lever {cb:.4f} = {100 * cb / ca:.1f}% (at most 80% asked: {'yes' if cheaper else 'no'})")
        print(f"    defects per run: plain {[len(FOUND[r]) for r in plain]} mean {a:.2f}, lever {[len(FOUND[r]) for r in lever]} "
              f"mean {b:.2f}")
        print(f"    found by two or more plain runs: {len(twice)}; of those, by no lever run: {', '.join(lost) or 'none'}")
        once = sorted(d for d in union(plain) - union(lever) if d not in twice)
        print(f"    found by one plain run and no lever run (not counted by the rule): {', '.join(once) or 'none'}")

    print("\n5. the rule on runs that do not differ (thought of after the runs)")
    print("  the lever never fired, so the six runs of a model are six runs of one loop; every way to call three of them")
    print("  plain and three lever, and the verdict the rule gives:")
    for m in MODELS[:2]:
        six = side(m, "plain") + side(m, "lever")
        out = Counter(rule(p, [r for r in six if r not in p], 0)[0] for p in combinations(six, 3))
        print(f"    {m}: " + ", ".join(f"{k} {v} of {sum(out.values())}" for k, v in out.most_common()))

    print("\n6. two versions of a model, plain form only: facts of these runs, no ranking")
    for name in ("Sonnet", "Opus"):
        new, old = side(f"{name} 5.6", "plain"), side(f"{name} 5.5", "plain")
        for v, rs in (("5.6", new), ("5.5", old)):
            print(f"  {name} {v}: cost {', '.join(f'{COST[r]:.4f}' for r in rs)} (mean {mean([COST[r] for r in rs]):.4f}); "
                  f"defects {', '.join(str(len(FOUND[r])) for r in rs)}; distinct {len(union(rs))}")
        print(f"    by both {len(union(new) & union(old))}, by 5.6 alone {len(union(new) - union(old))}, "
              f"by 5.5 alone {len(union(old) - union(new))}")

    print("\n7. the model declared free that is billed ($0.05 a call, cap $0.10, 100 requests)")
    for f in table("free_model.tsv"):
        print(f"  {f['code']:28s} {f['requests']:9s} prices {f['prices']:9s}: sent {f['sent']:>3s}, spent ${f['spent_usd']}")


if __name__ == "__main__":
    main()
