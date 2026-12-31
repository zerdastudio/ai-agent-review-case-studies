# More readings, same rule: what twelve short AI reviews found in code that had passed three rounds of critique

*By Daniel Accatino · Zerda Studio*

*Part 4 of 7 in the series ["Reviewing the work of AI agents"](README.md). Part 1: ["What a reviewer agent changed, and what it did not"](part-1-what-a-reviewer-changed.md). Part 2: ["What the reviewer flagged"](part-2-what-the-reviewer-flagged.md). Part 3: ["Cross-Family Critiques on Technical Assets"](part-3-cross-family-critiques.md). Part 5: ["Eighteen reviews before a release"](part-5-eighteen-reviews-before-a-release.md). Part 6: ["A second AI review"](part-6-a-second-ai-review.md). Part 7: ["After the fixes"](part-7-after-the-fixes.md).*

Twelve short readings by three Claude models, each bound to prove every finding with a case that fails, found 17
defects not yet fixed in one step of a public reasoning engine. 15 of them were already in the code two critics of
two model families had read; 13 of those 15 the critics had never reported. All 42 failing cases written exited 1 on
the code their run read; one showed a wrong docstring, not a code defect. The runs do not say which model reviews
better.

## The question

Circle Kingdom is a reasoning engine published as a research project
([zerdastudio/circle-kingdom](https://github.com/zerdastudio/circle-kingdom), release commit `9b21081`). One of its
steps, the bridge that lets another program hand it work, went through three rounds of critique before release, by
two critics of two model families: a Claude critic, the same reviewer agent whose work parts 1 and 2 measure, and a
Codex critic. The Codex critic read the first round only; the third round was read by the Claude critic only.

The Claude critic already worked by one rule: no finding without a case that fails. That rule makes every reported
finding checkable. It does not say whether a reviewer working by it still misses defects.

**After three rounds of critique, what do more readings find when each is held to the same rule?**

## What was done

**The code.** Three versions of the same step: the version of 20 December 2026, before the fixes, the one the two
critics had read; the version after three rounds of critique; and, for the last three runs, that version with the
first two fixes of the fourth round. The fingerprints of the three versions, and of the twelve runs' diffs, are in the
cases folder ([cases/part-4](cases/part-4/README.md#fingerprints)); the versions themselves are not public.

The release's tests name their sections by review. "The review of the 3c code" and "the second review" hold the fixes
of the first round: the Claude critic's findings and the Codex critic's. The fixes of the second round went into the
same sections, and the third round passed with nothing new to fix. "The third review" is the twelve runs of this
piece: its sections hold the tests of L11 to L17, while most tests of L1 to L10 went into the sections of the first
two reviews, next to the code they hold (the table below gives each test's place). "The fourth review" and "the fifth
review" came after these runs.

**The task.** Find defects in the real code. A finding counts only with a case: a script that runs the code and exits
1. Suspicions without a case do not count; every run listed several, and four are kept as things to look at.

**The runs.** Twelve, by three models (Sonnet 5.5, Opus 5.5, Fable 5.2), at most ten minutes each, in three forms: one
call; one call told to use all the time it has; a loop of several calls in the same session (about seven minutes per
run).

**The check.** Every case was re-run outside the bench, with the project's own Python, by the author agent. The Claude
critic had a subagent of its own re-run all 42 cases on four versions of the code, and recounted the totals itself.
After the release, every case was run again on a fresh clone of it.

## What was found

### The twelve runs

| Run | Code | Form | Model | Cost (USD) | Time (s) | Cases | Items from the critics' list | New defects |
|---:|---|---|---|---:|---:|---:|---:|---|
| 1 | 20 Dec | one call | Sonnet | 0.58 | 133 | 1 | 1 | none |
| 2 | 20 Dec | one call | Opus | 0.48 | 66 | 2 | 2 | none |
| 3 | after round 3 | one call | Opus | 0.39 | 77 | 2 | n/a | L1, L2 |
| 4 | after round 3 | one call | Sonnet | 0.30 | 71 | 2 | n/a | L1, L2 |
| 5 | 20 Dec | use the time | Sonnet | 0.57 | 136 | 1 | 1 | none |
| 6 | 20 Dec | use the time | Opus | 0.64 | 77 | 1 | 1 | none |
| 7 | 20 Dec | loop | Sonnet | 1.74 | 427 | 3 | 2 | L3 |
| 8 | 20 Dec | loop | Opus | 2.69 | 428 | 8 | 4 | L2 (and one outside the count) |
| 9 | 20 Dec | loop | Fable | 3.77 | 459 | 7 | 2 | L2, L3, L4, L5, L6 |
| 10 | after round 3 + 2 fixes | loop | Opus | 2.53 | 424 | 4 | n/a | L7, L8, L9, L10 |
| 11 | after round 3 + 2 fixes | loop | Sonnet | 2.19 | 405 | 4 | n/a | L8, L11, L12, L13 |
| 12 | after round 3 + 2 fixes | loop | Fable | 5.57 | 396 | 7 | n/a | L3, L5, L8, L14, L15, L16, L17 |
| **Total** | | | | **21.45** | | **42** | **5 distinct** | **17 distinct** |

- **42** is the sum of the cases column: every failing case written. **26** of them are cases of the 17 defects; the
  other 16 are items the critics had already found, the case outside the count, and the documentation defect.
- **17** is the number of distinct defects in the last column, L1 to L17. Several were found more than once.
- **The critics' list is a different set.** It had 18 items, two of them the author agent's own. The seven runs on the
  20 December code found 5 of them again (the column counts hits). Runs on the later code could not: those items were
  already fixed ("n/a").
- **Outside the count (run 8).** Opus proved a real defect that is not among the 17: one malformed state file, under a
  name no guard covered, stayed half loaded. It fails on the 20 December code and passes after round 3, because a fix
  written in round 2 for another item had closed it. Counting it, there would be 18.

### Where the 17 came from

- **15** were already in the 20 December code, the code the two critics read.
  - **2** were incomplete fixes of findings the critics had made: one fix caught one kind of error and not the other
    (L11); one finding named the problem, but its case tested only half of it (L12).
  - **13** were never reported by the critics.
- **2** were born later: L1 in a function written in round 3, and L17, reachable only after L1 was fixed.

Three of them:

- **A count that grows while it says no** (L16). `link arm` on an allowance that could not be read answered "Not done"
  and still wrote a grant for the requested amount. Every retry wrote another.
- **A number that switches a limit off** (L8, found in three runs). A NaN cooldown was accepted and meant no cooldown:
  with a batch of one, every envelope opened a paid circle.
- **A hole in a fix from the preceding round** (L1). `days_or_none(10**400)` raised `OverflowError`, out of a hook
  declared never to raise.

### The 17 in the release

All 17 are fixed in the release, and each has a test there. Line numbers are those of commit `9b21081`.

| Defect | What it was | Found in run (case) | Where the fix is in the release | The release's test that holds it |
|---|---|---|---|---|
| L1 | `prince.days_or_none(10**400)` raised `OverflowError`, out of a hook declared never to raise | 3 Opus (01), 4 Sonnet (01) | `prince.py`, `days_or_none` | `test_ponte_k2.py` [16], lines 3996-4006 |
| L2 | `Garrison.forget()` removed the file named after the key, not the file the orphan was read from | 3 Opus (02), 4 Sonnet (02), 8 Opus (04), 9 Fable (04) | `circle_garrison.py`, `forget` and `_orphan_files` | `test_circle_garrison_guard.py` [21] (l), line 2132 |
| L3 | a state file whose `spec_key` is not a text, next to another orphan, made the Garrison's constructor raise | 7 Sonnet (02), 9 Fable (02), 12 Fable (01) | `circle_garrison.py`, `_load` | `test_circle_garrison_guard.py` [21] (m), line 2157 |
| L4 | the correction for a clock that went back stayed in memory, and every restart reset the cooldown | 9 Fable (05) | `circle_garrison.py`, the clock-back branch and its save | `test_circle_garrison_guard.py` [21] (o), line 2182 |
| L5 | a Tower that raised inside `queue_opening` kept the opening's receipts alive | 9 Fable (06), 12 Fable (12, adapted) | `prince.py`, `Prince.queue_opening` | `test_ponte_k2.py` [17], line 4395 |
| L6 | when the Garrison failed to save, the Tower reported it only once a second envelope was waiting | 9 Fable (07) | `prince.py`, `garrison_state_not_saved` | `test_ponte_k2.py` [17], line 4418 |
| L7 | the Tower cuts a slug at 80 characters, so two long names became one entry | 10 Opus (01) | `prince.py`, the digest in `Prince._refuse_inbound` (`TOWER_SLUG_CHARS`) | `test_ponte_k2.py` [18] (b), line 4587, and [19], lines 4814 and 4821 |
| L8 | a NaN cooldown was accepted and meant no cooldown: with a batch of one, every envelope opened a paid circle (an infinite one was accepted too, and meant the circle never opened again) | 10 Opus (02), 11 Sonnet (30), 12 Fable (03) | `circle_garrison.py`, `Watch`; its twin `circle_pro.py`, `CircleSpec` | `test_circle_garrison_guard.py` [21] (p), line 2206 |
| L9 | an orphan whose queue held entries that are not envelopes counted as read whole | 10 Opus (03) | `circle_garrison.py`, `_load` | `test_circle_garrison_guard.py` [21] (q), line 2243 |
| L10 | `forget()` reported the orphan's envelopes as discarded even when it could not remove their file | 10 Opus (04) | `circle_garrison.py`, `forget` | `test_circle_garrison_guard.py` [21] (r), line 2260 |
| L11 | a `received/` folder that is a symlink made `_read_receipt` stop before it looked in `done/`, so its caller counted a receipt it could have read as unreadable | 11 Sonnet (10) | `prince.py`, `_read_receipt` | `test_ponte_k2.py` [18] (a), line 4530 |
| L12 | `first_ts` was checked in one branch of the loader and not in the other | 11 Sonnet (20) | `circle_garrison.py`, `_load` | `test_circle_garrison_guard.py` [22] (s), line 2319 |
| L13 | two different reasons shared one Tower slug, and the Tower kept only the last | 11 Sonnet (40) | `prince.py`, `_say_once` | `test_ponte_k2.py` [18] (b), line 4552 |
| L14 | a saved queue longer than the ceiling was cut at load with no count and no log line | 12 Fable (02) | `circle_garrison.py`, `_load` | `test_circle_garrison_guard.py` [22] (t), line 2331 |
| L15 | `forget()` on an orphan whose queue was a non-zero number raised | 12 Fable (04) | `circle_garrison.py`, `forget` | `test_circle_garrison_guard.py` [22] (u), line 2354 |
| L16 | `link arm` on an allowance that could not be read answered "Not done" and still wrote a grant for the requested amount; each retry wrote another | 12 Fable (05) | `prince.py`, `arm`; `circle_king.py`, `cmd_link` | `test_ponte_k2.py` [18] (c), line 4590 |
| L17 | the message refusing a huge `keep_days` raised on `repr()` of an integer over 4300 digits | 12 Fable (11) | `prince.py`, `shown` | `test_ponte_k2.py` [18] (d), line 4646 |

Every case in the "found in run" column exits 1 on the code its run read and 0 on the release; L5's case from run 12
after a two-line change to its stand-in Garrison, which lacked a method the released code calls (limit 10). The two
test files pass on a fresh clone as part of the release's 35 offline tests, in a new environment built from
`requirements.txt` alone. Of the tests for L1 to L10, six say "found by the Lab's review"; the table, not a search for
one phrase, is the guide.

### The 42 cases on the versions of the code

| Version | Cases that exit 1 |
|---|---:|
| 20 December | 42 |
| after round 3 | 27 |
| after round 3 + 2 fixes (last three runs) | 21 |
| the release, commit `9b21081` | 1 |

On a version a run did not read, a case can exit 1 for another reason (a function that does not exist yet); only the
version each run read is the test of its case.

The one left on the release is a documentation defect, not a code defect: a docstring promised the opposite of a
choice a test keeps on purpose. The docstring was corrected; the behaviour is intended. On the release, 40 cases exit
0 and one exits 2 (limit 10).

### Coverage

Of the 17 defects, **13 were found by one model only**, in these runs; 4 (L1, L2, L3, L8) by more than one.

### The same method, a second time

Another part of Circle Kingdom, the "rejected key" package, had also passed three rounds of critique. Three runs, one
per model: **13 failing cases, all of them exit 1 when re-run** by the author agent; **5.62 dollars**. The thirteen
cases are nine distinct defects, counting a key whose shape the mask does not know and a key the provider sends back
already cut as two: three were found independently by more than one model (one by all three), six by one model only.
Seven cases were fixed with five small changes; six were declared as limits, a choice the Claude critic checked by
measuring it. Its runs, cases and outcomes are in this part's data (`rejected_key.tsv`). Four of the five fixes are in
the release, in `circle_smuggler.py`; the one labelled F3 in `rejected_key.tsv` is in a twin of that file outside the
release. The tests that hold them also test that twin, and are not in the release either.

## Limits

1. **Ten minutes per run.** The critics had hours.
2. **"New" means "not yet fixed", not "never seen by anyone".** The Codex critic read only the first round.
3. **Not a blind reading.** The models started with the same request and design the critics had received, where
   earlier findings are written. In the last three runs the code comments also showed where earlier runs had found
   defects: L10, L15 and L17 sit in or next to those places.
4. **One clean comparison with the critics, and it is small.** The items only the Codex critic reported are the only
   ones the models could not read anywhere: they found 2 of 9 again.
5. **Who found what inside a run is not measured** when the run used subagents. Runs 11 and 12 used subagents of a
   model the log does not record: "found by the Fable run" means the run led by Fable.
6. **The code and the forms changed between runs** (the Code and Form columns). The loop form was added after the
   first six runs. The only common reference is the table of the 42 cases on the versions of the code.
7. **No replicas.** "Found by one model only" means in these runs; with a second run another model might find it. The
   runs do not rank the models: Fable ran in the loop form only, and the last three runs read code where the easier
   defects were already fixed.
8. **Cost** is at the prices of 21 December 2026, the day of the runs: about 1.26 dollars per defect (21.45 / 17).
   Loop runs left three to eight cases; short runs (one to two and a half minutes) one or two.
9. **Critic, checker and recounter are not independent.** The Claude critic is the project's reviewer agent of parts 1
   and 2. A subagent of it re-ran the 42 cases, and it recounted the totals.
10. **One case was adapted to run on the release.** Case 12 of run 12 (L5) uses a stand-in that lacks a method the
    release asks for since a later fix; on the release it exits 2 and says its premise does not hold. With two lines
    added to the stand-in, it exits 1 on the code its run read and 0 on the release. The other case of L5 (run 9)
    needs no change.

## Check it yourself

- The release: [zerdastudio/circle-kingdom at `9b21081`](https://github.com/zerdastudio/circle-kingdom/tree/9b21081e6c3c01cb2f390ce590d401073653ceeb).
  Every fix and every test in the table is there; the two test files run from a fresh clone.
- The 26 cases of the 17, as the models wrote them (in Italian or English, as written), with the two-line adaptation
  of case 12 and the fingerprints of the three versions and the twelve diffs: [cases/part-4](cases/part-4/). Each can
  be run on a clone of the release and exits 0 (one with a two-line adaptation).

## Data

Five tables, with no file names and no quotes, and a script that recounts from them the run, case, cost and defect
counts of this part ([`recount.py`](data/part-4/recount.py), standard library only; expected output
[`recount_output.txt`](data/part-4/recount_output.txt)):

- [`runs.tsv`](data/part-4/runs.tsv): the twelve runs, with the version of the code each read, its form, model,
  cost and time.
- [`cases.tsv`](data/part-4/cases.tsv): the 42 cases, what each proves, and its exit on the four versions of the
  code.
- [`defects.tsv`](data/part-4/defects.tsv): the 17 defects, whether each was already in the code the critics read,
  and whether they had reported it.
- [`critics_items.tsv`](data/part-4/critics_items.tsv): the 18 items of the critics' list, and who had found each
  (`author_agent` for the author agent's own two).
- [`rejected_key.tsv`](data/part-4/rejected_key.tsv): the 13 cases of the second use of the method, the defect each
  proves and what was done with it.

The tables cannot recount why a case counts for a defect: that is in the cases. Only the 26 cases of the 17 are
published; the other 16 cases, the 13 of the rejected key, the critics' list itself, and the runs' lists of findings
stay private.

## Next

Part 3 looks at critics of four model families; this part asks what more readings add after them. Circle Kingdom's
own case study, read from its release notes, is in its repository:
[case-study.md](https://github.com/zerdastudio/circle-kingdom/blob/main/case-study.md). Questions on this case:
[open an issue in this repository](https://github.com/zerdastudio/ai-agent-review-case-studies/issues).
