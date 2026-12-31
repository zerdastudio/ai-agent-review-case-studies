# What a reviewer agent changed, and what it did not: 157 deliveries of one developer's AI agents

*By Daniel Accatino · Zerda Studio*

*Part 1 of 7 in the series ["Reviewing the work of AI agents"](README.md). Part 2: ["What the reviewer flagged"](part-2-what-the-reviewer-flagged.md). Part 3: ["Cross-Family Critiques on Technical Assets"](part-3-cross-family-critiques.md). Part 4: ["More readings, same rule"](part-4-more-readings-same-rule.md). Part 5: ["Eighteen reviews before a release"](part-5-eighteen-reviews-before-a-release.md). Part 6: ["A second AI review"](part-6-a-second-ai-review.md). Part 7: ["After the fixes"](part-7-after-the-fixes.md).*

On fixes to the production system, the 14 delivered after a reviewer agent was placed before delivery went through 17
recorded correction rounds (12 of the 14 had at least one); the 20 delivered before that have a record (of 22) went
through 6 (5 of the 20). On defects found in the 14 days after delivery, the study could not tell the two periods
apart: no test passed its threshold.

## The question

One developer builds a private multi-agent project with AI coding agents. Until mid-October 2026 the work was done
with single agents in chats, and the developer checked their deliveries in person, carrying them by hand to another
chat for an audit. From 15 October a second AI agent, the reviewer, stands between the author agent and delivery: the
author sends a delivery in a letter, the reviewer answers with a verdict and a list of defects, and the author sends a
corrected version until the reviewer passes it.

Before, almost all the defects stopped before a delivery were named by the developer, by hand; after, almost all by
the reviewer agent.[^who] That is what "before" and "after" mean here. The reviewer is one part of a larger system:
around the loop are an operator agent that installs what is delivered, other formations of agents, and written rules for
how they exchange work. This study measures the loop only. The developer is its author.

**When the reviewer came in, what changed in the record of the work, and what did not?**

A delivery of this project ends with a release note. There are 157 dated ones, from 20 July to 27 November 2026.
They are the unit of the study.

## What was read

**157 release notes**: 114 dated before 19 October 2026 and 43 from that day on (20 more have no date and are out).
The cut was fixed before any result;
moving it to 15 October, the reviewer's first day, moves four notes and none of the fixes counted below.

For each note, a search tool looked in the record around it: the developer's exported chats with the agents (316
conversations before the cut), the letters between the agents (5,440, from 1 October), the later release notes, and
the dated lines of two to-do files. It ran twice per note, on the seven days up to the note's date and on the 21 days
after it, and printed at most 75 places per run, each with 150 characters of context on either side. A reader could
open 2,000 characters around a place, and once the 2,000 after them: no source was read whole.

Each note has one **kind** (`fix`, `build`, `change`, `docs`, `infra`, `measure`) and one **system**: the production
system, which is the part of the project that turns orders into finished tasks (61 notes), the reasoning engine (22),
the client layer (5), shared parts (12), or several of them at once (51); 6 notes have none recorded. From the places,
two readers wrote down for every note:

- **stopped**: a defect named before the delivery by someone other than the author;
- **escaped**: a defect named in the 14 days after the delivery;
- **round**: a new version of the same delivery, sent after the first was shown or checked and before the release (a
  delivery sent back once and passed on its second version has one round);
- the developer's own corrections and decisions on the work (described in the tables, not compared here).

Every item carries its place, its date and an exact quote. A count with no usable source is written `missing`, never 0.

| kind | notes | before / after |
|---|---|---|
| fix | 84 | 65 / 19 |
| build | 31 | 20 / 11 |
| change | 25 | 16 / 9 |
| docs | 11 | 10 / 1 |
| infra | 3 | 1 / 2 |
| measure | 3 | 2 / 1 |

## Results

Only work of the same kind is compared. A difference is called **visible** only if it meets four conditions fixed
before any result: a permutation test corrected over all 21 tests of the study (Holm, p < 0.05); a ratio of the means
of at least 1.5; the same direction, with uncorrected p < 0.10, on each of the two readers' counts alone; and the same
direction, with uncorrected p < 0.10, on the rates per 100 places printed in a **same-medium** comparison, where the
"before" side is only the notes of 1-18 October, when the work was already carried in letters. A kind needs 8 notes
with a value on each side to be tested at all. Anything else is "not visible", which is not "equal".

**Intervals, added after v1.0.** Next to a test, the difference of the two means now has a 95% interval, from
resampling the notes of each period 10,000 times. The intervals are not corrected for the number of tests; what
counts as visible is still decided by the corrected p. On groups this small they are rough, and tend to come out too
narrow.

Two groups reach every minimum on rounds and on stopped defects: fixes on all systems, and **fixes to the production
system** (22 before and 14 after). Only the second shows a visible difference.

### After the reviewer, a fix went through more recorded correction rounds

| fixes to the production system | before | after | corrected p | difference of the means (95% interval) |
|---|---|---|---|---|
| rounds | 6 in 20 fixes (mean 0.30) | 17 in 14 (1.21) | 0.0096 | 0.91 (0.45 to 1.39) |
| rounds, without those recorded only in the note itself | 2 in 20 (0.10) | 14 in 14 (1.00) | 0.0021 | 0.90 (0.49 to 1.36) |
| same medium: rounds | 1 in 11 (0.09) | 17 in 14 (1.21) | not corrected: 0.0004 | 1.12 (0.69 to 1.57) |
| same medium: rounds per 100 places printed | 0.12 | 2.47 | not corrected: 0.0015 | 2.35 (1.12 to 4.14) |

On fixes to the production system, the 14 delivered after a reviewer agent was placed before delivery went through
**17 recorded correction rounds** (12 of the 14 had at least one); the 20 delivered before that have a record (of 22)
went through **6** (5 of the 20). Each reader's counts alone give the same picture (6 and 5 rounds before, 17 after
for both).

Where the rounds are recorded differs too. Of the 6 rounds before, 4 are known only because the release note itself
mentions them, 1 is in a chat and 1 in a letter to the operator. Of the 17 after, 14 are in the letters between author
and reviewer (10 written by the author, 4 by the reviewer) and 3 only in the note.

### On defects found after delivery, the study could not tell the two periods apart

On defects found in the 14 days after delivery, the study could not tell the two periods apart: **no test passed its
threshold**, in any kind of work. For the fixes to the production system with a value (15 before, 13 after: for the
others no source of the count was found, and they are not counted as 0) the mean goes from 0.53 to 0.08 defects per
fix, and the test does not pass (p 0.12 before correction). When the later defects that the record could not tie to
one delivery are added, the two means are level (1.00 and 0.92).

Here the interval and the test do not say the same thing. The 95% interval of the difference runs from -0.98 to
-0.05 and leaves zero out, while the test does not pass. Both are reported, and the comparison stays not visible.
Only 1 of the 13 fixes after has such a defect, so the resampled "after" side hardly varies and the interval comes
almost only from the "before" side: the case in which these intervals come out too narrow. With the defects the
record could not tie added, the interval runs from -1.07 to 0.99.

So the record shows the reviewer being used before delivery. It does not show fewer defects after it.

### Defects stopped before delivery: visible, with a reservation

The defects stopped before delivery on the same fixes go from a mean of 0.70 to 3.86 (corrected p 0.0072; 95%
interval of the difference 1.73 to 4.54), and meet all four conditions. But 27 of the 54 "after" items, and 5 of the
14 before, are recorded only in the release note itself. Without them the means are 0.45 and 1.93, in the same
direction (interval 0.31 to 2.82), with a p of 0.013 that would not pass the correction. This variant was not among
the tests fixed in advance; it is reported so that the result above is not read for more than it holds.

### The other kinds of work

| kind | notes with a value | rounds, mean | stopped, mean | called |
|---|---|---|---|---|
| fix, all systems | 53 / 19 | 0.68 → 1.58 | 1.92 → 4.00 | not visible |
| build | 17 / 11 | 1.18 → 2.64 | 4.06 → 11.82 (lower end) | not visible |
| change | 13 / 9 | 0.85 → 1.44 | 3.00 → 3.44 | not visible |

For the fixes on all systems, the rounds pass the corrected test but not the same-medium comparison (without the
rounds recorded only in the note they pass all four conditions, 0.32 → 1.26, reported beside as the rules say), and
the stopped defects do not pass the correction. For builds both pass the corrected test, but only 3 "before" builds
fall in the same-medium window, so by the rule fixed in advance nothing is called. `docs`, `infra` and `measure` have
too few notes after the cut.

## A sub-case on the same material: Opus against Fable

The two readers were two models, each alone on the same notes: Claude Fable (`claude-fable-5-2`) and Claude Opus
(`claude-opus-5-5`). They had the same orders, the same search tool and the same limits. The merged record, 884 items,
is the reference: an item one reader had and the other did not entered it only if its quote was found word for word
at its place and it fitted the definitions.

| | Fable | Opus |
|---|---|---|
| its items confirmed in the merged record | 843 | 764 |
| its items that the merge rejected | 60 | 29 |
| items of the merged record that it left out | 41 | 120 |
| time, all counted runs | 331 min | 247 min |
| calls that opened a place | 1,072 | 639 |

Reading the same 157 notes with the same tool and the same orders, **Fable left out 41 of the 884 items in the merged
record and Opus 120**. Opus had fewer of its own items rejected by the merge (29 against 60) and finished each of the
33 batches sooner (247 minutes against 331 in all).

Per note, Opus left out more items than Fable on 63 notes and Fable more than Opus on 14; on 80 they left out the
same number. The exact sign test fixed in advance gives p 1.4 × 10⁻⁸ on those 77 notes: Opus left out more on 82% of
them (exact 95% interval 71% to 90%). Four of Opus's 29 rejected
items are a reading no rule decided (the one range in the tables); counted the other way they are 25, and the test
does not change side.

This holds for this extraction on this material, in one run per model. It is not "one model is better": one left out
less, the other was faster and was rejected less. Fable's sheet was the base of the merge and the judge of the merge
was Opus; both facts are limits.

## Method

- **Rules before results.** The definitions, the cut, the minimum per kind, the tests and the four conditions were
  written and reviewed before any comparison between the periods was run, and each later change of the rules has
  a version and a reason. A rule written on a batch's own differences could not be what made that batch pass.
- **Two readers, alone.** Each of the 33 batches was read by both models in separate sessions that could not open
  each other's output. From the eighth batch on, the batches were launched in blocks that mix the two periods.
- **Agreement, batch by batch.** On the kind of a note the two readers agree on 144 of 157 notes (91.7%). On the
  counts, 16 batches met the thresholds fixed in advance and 17 did not: those were merged item by item under written
  rules, and one cell entered as a range. Two batches were read again once, under clearer rules.
- **The merge, by the quote.** A third agent (Claude Opus, the same model as one reader) merged the two sheets. Every
  quote was checked against its place by a script, and each of its 601 decisions is one written row with its reason.
- **The reviewer rebuilt the merge** from the batch files at every block, byte for byte, and read the decisions.
- **Two recounts, neither by a person.** The author agent and the recounter (the project's reviewer agent, an AI
  model) each recounted the numbers above with a program of their own, with exact permutation tests in place of the
  study's 10,000 random shuffles. The corrected p values
  are the study's; the others are the exact ones. The items confirmed and rejected per model come from the study's
  own tables and were not recounted from the readers' sheets. The intervals were recounted too: the recounter's own
  program, written apart, gives the same limits.
- **79 runs**, all on a subscription: 2 for a pilot that counts for nothing, and 77 for the batches, with the
  repeats.

## Limits

- **These are recorded rounds.** Before, the work was carried in chats, and many had been deleted before the study
  was thought of: what survives is not a sample of all of it. After, it is carried in letters, which are kept. The
  same-medium comparison narrows this and does not remove it: in the notes of 1-18 October the reviewer was not there
  yet, or had just arrived. It says that the letters of before carry almost no rounds (1 in the 11 fixes), not
  that almost none happened.
- **More rounds is not better work.** It says the reviewer is used before delivery.
- **Only fixes to the production system** show a visible difference. For builds and changes the study says nothing,
  and on defects found after delivery the production fixes do not reach the same-medium minimum (4 notes before).
- **One project, one developer, one reviewer.** The readers, the judge of the merge and the reviewer are all models of
  one vendor.
- **No person checked a sample of the readings.** The two readers, the judge of the merge and both recounts are AI
  models.
- **The reviewer measured on the "after" side also checked the merge, and is the recounter.** It corrected classes and
  readings, also on notes of the "after" side. Its corrections are written rows, block by block.
- **The same search budget on both sides.** The "after" material is denser: a cap cut the search on 42 of the 43 notes
  after, against 68 of the 114 before in the run on the seven days up to the note and 72 in the run after it. A count
  on the "after" side is more often a lower bound.
- **The intervals are rough.** They are percentile intervals on groups of 11 to 20 notes, added after v1.0 and not
  corrected for the number of tests. They describe which notes were drawn, not the readers' errors. Run again by
  the recounter with two other seeds, no limit of the series moved by more than 0.10, and no percentage by more than
  one point.
- **Two of the 22 earlier fixes** have no usable source for their rounds and are out.
- **Who named a defect** is the two readers' reading, merged, not a recorded field. After the cut the developer
  worked in sessions that no longer exist, so the developer's own checks by hand in that period are not in the record.
- **The defects left out by each model, by type of item,** cannot be recounted from the published tables and are not
  reported.
- **The batches were sized for the smaller model**, so neither reached its own limit; the two readers had the same
  instructions but different notes of their own earlier runs; and the test on the items left out says nothing about
  size, since notes of one batch are not independent.
- The notes, chats and letters are in Italian.

## Data

Three tables, with no file names, no quotes and no places, and a script that recounts from them the counts, the
means, the uncorrected tests and the intervals of Results and of the model comparison ([`recount.py`](data/part-1/recount.py), standard
library only). The corrected p values and the figures of Method and Limits are the study's:

- [`notes.tsv`](data/part-1/notes.tsv): the 157 notes, with date, period, kind, system, the merged counts, the places the search printed, and
  each model's items confirmed, rejected and left out;
- [`rounds.tsv`](data/part-1/rounds.tsv): the 159 rounds, with the note, the version and where each is recorded;
- [`launches.tsv`](data/part-1/launches.tsv): the 79 runs, with model, batch, duration, calls, and whether a usage limit cut them.

The 884 items stay private: each one quotes a private chat or an internal letter. So the merge itself cannot be redone
from the published data; the tables hold its result.

## Next

Part 2 of the series reads the reviewer's letters of the same weeks: were the defects it flagged real, and were they
fixed?
Questions on this study: [open an issue in this repository](https://github.com/zerdastudio/ai-agent-review-case-studies/issues).

[^who]: Of the 211 defects stopped before a delivery in the 114 notes before the cut, 195 were named by the developer
    by hand; of the 254 in the 43 notes after, 249 by the reviewer agent. The two totals are not a comparison per
    note: for most kinds of work the study does not call that difference.
