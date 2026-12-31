"""Recount the numbers of the first half of part 7 from the tables beside it. Standard library only.

    python3 data/part-7/recount.py        expected output: data/part-7/recount_output.txt

The outcome of a defect on 2.0.6 follows from the exits of its cases: all 0, `corrected`; some 0 and some 1, `in_part`;
all 1, `documented` when a sentence or a warning says it now and `left` when nothing does. Where the exits alone would
say something else, the script prints it, and the note of the table says why.
"""
import csv
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def table(name, part="part-7"):
    with open(os.path.join(HERE, "..", part, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def line(counts):
    return ", ".join(f"{k} {counts[k]}" for k in sorted(counts))


cases, outcomes = table("cases.tsv"), table("outcomes.tsv")
of = {r["defect"]: r for r in outcomes}
votes = defaultdict(Counter)
for r in table("votes.tsv", "part-6"):
    votes[r["defect"]][r["judge"]] += r["vote"] == "yes"
for d, r in of.items():
    yes = [j for j, n in votes[d].items() if n >= 2]
    who = "both" if len(yes) == 2 else yes[0] if yes else "none"
    assert who == r["accepted_by"], d

print("1. The 398 cases, by exit")
for v in ("2_0_4", "2_0_5", "2_0_6"):
    print(f"   {v.replace('_', '.')}: {line(Counter({(r['run'], r['file']): r['exit_' + v] for r in cases}.values()))}")

print("\n2. The 42 defects that at least one judge accepted, on 2.0.6")
kept = [r for r in outcomes if r["accepted_by"] != "none"]
for o in ("corrected", "in_part", "documented", "left"):
    who = Counter("both" if r["accepted_by"] == "both" else "one" for r in kept if r["outcome_2_0_6"] == o)
    since = Counter(r["since"] for r in kept if r["outcome_2_0_6"] == o and r["since"])
    print(f"   {o:10} {sum(who.values()):2}  accepted by both judges {who['both']:2}, by one {who['one']}"
          + (f"  since {line(since)}" if since else ""))
print(f"   in all     {len(kept)}")
print(f"   the {len(outcomes) - len(kept)} that no judge accepted: "
      + line(Counter(r["outcome_2_0_6"] for r in outcomes if r["accepted_by"] == "none")))

print("\n3. What 2.0.5 was said to do about them (part 6), and what 2.0.6 does")
for s in ("cured", "warning", "words", "left"):
    print(f"   {s:8} {line(Counter(r['outcome_2_0_6'] for r in kept if r['said_of_2_0_5'] == s))}")

print("\n4. Outcomes that the exits alone would not give")
exits = defaultdict(Counter)
for r in cases:
    exits[r["defect"]][r["exit_2_0_6"]] += 1
for d in sorted(exits):
    e = exits[d]
    alone = "corrected" if set(e) == {"0"} else "all still there" if set(e) == {"1"} else "in_part" if set(e) == {"0", "1"} else "error"
    said = of[d]["outcome_2_0_6"]
    if alone != said and not (alone == "all still there" and said in ("documented", "left")):
        print(f"   {d}: exits {line(e)}; in the table: {said}")

print("\n5. The 205 cases of part 5 on the versions of zerda-llm-router, by exit")
router = table("router_cases.tsv")
for v in range(1, 6):
    c = Counter(r[f"exit_2_1_{v}"] for r in router)
    left = {r["defect"] for r in router if r[f"exit_2_1_{v}"] == "1" and r["defect"].startswith("D")}
    print(f"   2.1.{v}: {line(c)}; defects still shown: {len(left)} of {len({r['defect'] for r in router if r['defect'].startswith('D')})}")
