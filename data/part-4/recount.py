"""Recount the numbers of case 4 from its public tables.

runs.tsv            one row per run, in the order they ran.
                      code     the version of the code the run read: dec20 (20 December, the code the two critics
                               read), round3 (after three rounds of critique), round3_2fixes (round3 with the fixes
                               for L1 and L2)
                      form     one_call, use_the_time (one call told to use all its time), loop (several calls in
                               the same session)
                      cost_usd what the run was billed, at that day's prices; for a loop run, the last per-call
                               total of the session
                      seconds  wall-clock time of the run

cases.tsv           one row per failing case the runs wrote (42).
                      number   the case's number inside its run, as the piece cites it ("3 Opus (01)")
                      finding  the defect the case proves: L1..L17, the 17 defects of the piece; critics_item, an
                               item already on the critics' list; outside_count, the real defect of run 8 that a
                               round-2 fix had already closed; documentation, the docstring that promised the
                               opposite of a choice a test keeps
                      critics_item  the item of critics_items.tsv, for the rows that are one
                      exit_*   what the case exits with on each version of the code: the three versions the runs read,
                               and the release (commit 9b21081). 1 on a version a run did not read can come from a
                               function that is not there yet: only the version the run read tests its case
                      exit_release_adapted  case 12 of run 12 with two lines added to its stand-in (limit 10)

defects.tsv         one row per defect of the 17.
                      in_dec20_code  whether the defect was already in the code the critics read
                      critics        never_reported; incomplete_fix (a fix of a critic's finding that caught one
                                     kind of error and not the other, or a finding whose case tested half of it);
                                     born_later (in code written after the critics read it)

critics_items.tsv   the 18 items of the list the runs on the 20 December code were scored against, and who found
                    each before the runs: the Codex critic, the Claude critic, both, or the author agent (2 items).
                    The runs on later code could not find them again: those items were fixed.

rejected_key.tsv    the same method a second time, on another part of the code (the "rejected key" package): one
                    row per failing case of its three runs (number: the case's number inside its run), the defect
                    it proves (P1..P9), and what was done with
                    it: fixed (by which of the five fixes) or declared as a limit. Two cases share a defect when
                    they prove the same mechanism in the same place: P1 is a key whose shape the mask does not
                    know (three cases), P5 a key the provider sends back already cut, a separate mechanism.

The tables hold no file names and no quotes. What the cases say, and why a case counts for a defect, is in the
cases themselves (cases/part-4/) and is not redone here.

Usage: python3 recount.py        (standard library only)
"""
import csv
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
VERSIONS = (("exit_dec20", "20 December"), ("exit_round3", "after round 3"),
            ("exit_round3_2fixes", "after round 3 + 2 fixes"), ("exit_release", "the release, commit 9b21081"))


def table(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def labels(xs):
    return sorted(set(xs), key=lambda x: int(x[1:]))


def main():
    runs, cases, defects = table("runs.tsv"), table("cases.tsv"), table("defects.tsv")
    items, rk = table("critics_items.tsv"), table("rejected_key.tsv")
    model = {r["run"]: r["model"] for r in runs}
    missing = sorted({c["run"] for c in cases} - set(model), key=int)
    if missing:
        raise SystemExit(f"cases.tsv names runs that runs.tsv does not have: {', '.join(missing)}")
    by_run = defaultdict(list)
    for c in cases:
        by_run[c["run"]].append(c)

    print(f"1. the runs ({len(runs)})")
    for r in runs:
        cs = by_run[r["run"]]
        hits = sorted({c["critics_item"] for c in cs if c["finding"] == "critics_item"})
        new = labels(c["finding"] for c in cs if c["finding"].startswith("L"))
        extra = [c["finding"] for c in cs if c["finding"] in ("outside_count", "documentation")]
        print(f"  run {r['run']:>2}: {r['code']:13s} {r['form']:12s} {r['model']:6s} {float(r['cost_usd']):.2f} USD "
              f"{round(float(r['seconds'])):>3d} s, cases {len(cs)}, critics' items {len(hits)}, "
              f"new defects {', '.join(new) or 'none'}" + (f" ({', '.join(extra)})" if extra else ""))
    cost = sum(float(r["cost_usd"]) for r in runs)
    print(f"  runs {len(runs)} {dict(Counter(r['model'] for r in runs))}; cost {cost:.4f} USD = {cost:.2f}")
    for form in ("one_call", "use_the_time", "loop"):
        rs = [r for r in runs if r["form"] == form]
        secs = [float(r["seconds"]) for r in rs]
        n = [len(by_run[r["run"]]) for r in rs]
        print(f"  {form}: {len(rs)} runs, {min(secs):.1f} to {max(secs):.1f} s (mean {sum(secs) / len(secs):.1f}), "
              f"{min(n)} to {max(n)} cases")

    print(f"\n2. the cases ({len(cases)})")
    kinds = Counter(c["finding"] if not c["finding"].startswith("L") else "of the 17" for c in cases)
    print(f"  cases {len(cases)}: " + "; ".join(f"{k} {v}" for k, v in kinds.most_common()))
    print("  exit 1, version by version:")
    for col, name in VERSIONS:
        print(f"    {name}: {sum(c[col] == '1' for c in cases)}")
    rel = Counter(c["exit_release"] for c in cases)
    print("  on the release: " + ", ".join(f"exit {k}: {rel[k]}" for k in sorted(rel)))
    seventeen = [c for c in cases if c["finding"].startswith("L")]
    after = [c["exit_release_adapted"] if c["exit_release_adapted"] != "-" else c["exit_release"] for c in seventeen]
    print(f"  the {len(seventeen)} cases of the 17 on the release, case 12 of run 12 adapted: "
          f"{after.count('0')} exit 0")
    read = {"dec20": "exit_dec20", "round3": "exit_round3", "round3_2fixes": "exit_round3_2fixes"}
    code = {r["run"]: r["code"] for r in runs}
    print(f"  cases that exit 1 on the version their run read: "
          f"{sum(c[read[code[c['run']]]] == '1' for c in cases)} of {len(cases)}")

    print(f"\n3. the defects ({len(defects)})")
    found = defaultdict(list)
    for c in seventeen:
        found[c["finding"]].append(c)
    for d in defects:
        cs = found[d["defect"]]
        who = ", ".join(f"{c['run']} {model[c['run']]} ({c['number']})" for c in cs)
        print(f"  {d['defect']:3s} {d['in_dec20_code']:3s} {d['critics']:15s} found in run (case): {who}")
    print(f"  distinct defects {len(defects)}, all with a case: {all(found[d['defect']] for d in defects)}")
    in_code = [d for d in defects if d["in_dec20_code"] == "yes"]
    print(f"  already in the 20 December code: {len(in_code)}; of those: "
          + "; ".join(f"{k} {v}" for k, v in Counter(d["critics"] for d in in_code).most_common()))
    print(f"  born later: {sum(d['in_dec20_code'] == 'no' for d in defects)}")
    models = {d["defect"]: {model[c["run"]] for c in found[d["defect"]]} for d in defects}
    one = [k for k, v in models.items() if len(v) == 1]
    more = [k for k, v in models.items() if len(v) > 1]
    print(f"  found by one model only: {len(one)}; by more than one: {len(more)} ({', '.join(more)})")
    for m in ("Sonnet", "Opus", "Fable"):
        mine = [k for k, v in models.items() if m in v]
        alone = [k for k in mine if models[k] == {m}]
        print(f"    {m}: {len(mine)} defects, {len(alone)} by it alone")
    print(f"  cost per defect: {cost:.4f} / {len(defects)} = {cost / len(defects):.2f} USD")

    print("\n4. the critics' list")
    src = {i["item"]: i["found_by"] for i in items}
    print(f"  items {len(items)}: " + "; ".join(f"{k} {v}" for k, v in Counter(src.values()).most_common()))
    hit_cases = [c for c in cases if c["finding"] == "critics_item"]
    again = {c["critics_item"] for c in hit_cases}
    hits = sum(len({c["critics_item"] for c in by_run[r["run"]] if c["finding"] == "critics_item"}) for r in runs)
    dec20 = [r for r in runs if r["code"] == "dec20"]
    print(f"  found again by the {len(dec20)} runs on the 20 December code: {len(again)} distinct items "
          f"({hits} hits over the runs, {len(hit_cases)} cases)")
    for who in ("codex_critic", "both_critics", "claude_critic", "author_agent"):
        n = [i for i, s in src.items() if s == who]
        print(f"    {who}: {len([i for i in n if i in again])} of {len(n)}")

    print("\n5. the same method, a second time (the rejected key package)")
    rcost = {r["run"]: float(r["cost_usd"]) for r in rk}
    print(f"  runs {len(rcost)}, cases {len(rk)}, cost {sum(rcost.values()):.4f} USD = {sum(rcost.values()):.2f}")
    by_defect = defaultdict(set)
    for r in rk:
        by_defect[r["defect"]].add(r["model"])
    multi = [d for d, m in by_defect.items() if len(m) > 1]
    print(f"  distinct defects {len(by_defect)}: by more than one model {len(multi)} "
          f"(by all three {sum(len(by_defect[d]) == 3 for d in multi)}), by one model only "
          f"{len(by_defect) - len(multi)}")
    fixed = [r for r in rk if r["outcome"] == "fixed"]
    print(f"  cases fixed {len(fixed)}, with {len({r['fix'] for r in fixed})} fixes; cases declared as limits "
          f"{sum(r['outcome'] == 'declared_limit' for r in rk)} "
          f"({len({r['defect'] for r in rk if r['outcome'] == 'declared_limit'})} defects)")


if __name__ == "__main__":
    main()
