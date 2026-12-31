# What the reviewer flagged: 949 defects in 529 review letters between two AI agents

*By Daniel Accatino · Zerda Studio*

*Part 2 of 7 in the series ["Reviewing the work of AI agents"](README.md). Part 1: ["What a reviewer agent changed, and what it did not"](part-1-what-a-reviewer-changed.md). Part 3: ["Cross-Family Critiques on Technical Assets"](part-3-cross-family-critiques.md). Part 4: ["More readings, same rule"](part-4-more-readings-same-rule.md). Part 5: ["Eighteen reviews before a release"](part-5-eighteen-reviews-before-a-release.md). Part 6: ["A second AI review"](part-6-a-second-ai-review.md). Part 7: ["After the fixes"](part-7-after-the-fixes.md).*

## The question

In a private multi-agent project, one AI agent (the author) writes code, documents and installation packages, and
a second AI agent (the reviewer) reviews every delivery before it goes live. They talk through letters: the author
sends a delivery, the reviewer answers with a verdict and, when something is wrong, a list of defects, usually with a
label (`D1`, `D2`…) and a weight ("to fix", "blocking"). The author fixes or answers, and the reviewer closes.

An [earlier count](https://github.com/zerdastudio/zerdastudio/blob/main/case-study-manual-orchestration.md) looked at
the letters: of 476 verdicts, 66 sent the work back. That counts letters, not defects, and says nothing about whether
the defects were real. It also gives 54 of those 66 letters a labelled defect, because it counted only labels of the
form `D1`, `D2`…; here a defect is any item the letter gives a weight to, with or without a label, and all 66 have one.
This case counts the defects:

**Of the defects the reviewer flagged, how many were fixed, how many were unfounded, how many were left open, and how
long did they take to close? And are they different in the letters that stop a delivery and in those that let it
pass with notes?**

## What was read

Every letter from the reviewer to the author from 15 October to 20 November 2026, as an earlier table assigns them:
**529 letters** (24 with an uncertain addressee are left out). Their verdict, from that table:

| verdict | letters |
|---|---|
| pass | 190 |
| pass with notes | 220 |
| does not pass | 63 |
| mixed | 3 |
| unclear | 20 |
| no verdict | 33 |

A **defect** is one the letter gives a weight to ("to fix", "blocking", "high weight", "before installing"), opened in
that letter. Notes, opinions, things "to check" and references to a defect of an earlier letter are not defects.

For each defect, two readers followed the letters that came after it, up to the one that says how it ended, and wrote
one outcome:
- **fixed**: the author fixed it and the reviewer closed it;
- **unfounded**: the reviewer withdrew it, or the author showed it was not there and the reviewer agreed;
- **accepted**: the author acknowledged it and chose not to fix it, with a reason, and the reviewer took note;
- **superseded**: the work was withdrawn or redone from scratch;
- **unresolved**: the letters do not say how it ended.

## Results

### 949 defects, 883 seen by both readers

The two readers found 915 and 917 defects. **883 are the same defect** for both; 66 were seen by one reader only
(32 and 34). The counts below are on the 883 pairs, and on the pairs where the two readers agree, unless stated.

### Almost nine in ten were fixed; one was unfounded for both readers

| outcome (both readers agree) | defects |
|---|---|
| fixed | 738 |
| unresolved | 84 |
| accepted | 11 |
| unfounded | 1 |
| superseded | 0 |
| **together** | **834** |
| the two readers disagree | 49 |

Of the 834 defects with an agreed outcome, **738 (88%) were fixed and closed by the reviewer** (95% interval: 84% to
92%). One was unfounded:
after the author's answer, the reviewer withdrew it with a note at the top of the same letter, "point 2 was false:
the live measurement is there… I had looked for it only inside that item".

"Fixed" is what the letters say: the reviewer closed the defect. It measures the review process, not the quality of
the fix.

### Most defects were in letters that did not stop the delivery

| letters | letters | with a defect | defects (pairs) | fixed | accepted | unfounded | unresolved |
|---|---|---|---|---|---|---|---|
| stop the delivery (does not pass, mixed) | 66 | 66 | 338 | 296 | 4 | 0 | 19 |
| all the others | 463 | 207 | 545 | 442 | 7 | 1 | 65 |

Outcome columns count the pairs with an agreed outcome (319 and 515).

**545 of the 883 defects (62%) were in letters that did not stop the delivery** (95% interval: 54% to 70%), mostly
"pass with notes" (513);
"all the others" also holds the unclear letters and those with no verdict (18 of the 545). A count of the letters
that sent the work back sees 66 letters and misses them.

They are also where the letters say least about how a defect ended: of the 84 unresolved, **65 are in letters that
did not stop the delivery** (13% of those defects, against 6% in letters that stop it). "Unresolved" does not mean
"still open": a defect may have been fixed without any letter saying so. One reading, not measured here: when a
letter stops a delivery, the next letter has to close it; when it does not, nothing asks for a closing letter.

### A third reader from another vendor

The reviewer, the author and the two readers are models of one vendor. On the 64 defects where the outcome matters most,
a third reader from another vendor (an OpenAI Codex agent; its model is not recorded in the material) read the same
letters alone, without the other two outcomes, and could also answer "not a defect". The rule to combine the three was
written before it ran.

| defects | how many | after the third reader |
|---|---|---|
| the two readers disagree | 49 | 42 settled two against one: 28 fixed, 7 unresolved, 6 superseded, 1 unfounded; 7 stay disputed (the third gave a third outcome: 4 "fixed", 3 "not a defect") |
| both readers say accepted | 11 | 6 accepted for all three; 5 two against one (the third: 3 "fixed", 2 "unresolved") |
| both readers say unfounded | 1 | unfounded for all three |
| one reader only, accepted or unfounded | 3 | 1 accepted for both readings; 2 "not a defect" for the third |

So, with the third reader, the unfounded defects are **two**: the one all three readers agree on, and one settled two
against one. The counts above do not change: the third reader adds a table, it does not rewrite the readers' tables.

### Weight and kind

Blocking, by the reviewer's own word: **65** of the 873 pairs where the readers agree on the weight; 57 of them in the
letters that stop a delivery, 8 in the others. The other 808 are "to fix".

The kind, one word per defect from a closed list fixed before reading (pairs where the readers agree, 779):

| kind | defects |
|---|---|
| code: a program does the wrong thing | 362 |
| text: a sentence says more or other than the facts | 183 |
| security: permissions, secrets, network | 92 |
| test: a test or case that does not prove what it says | 92 |
| process: a skipped step, a letter without evidence | 29 |
| number: a count, a fingerprint, a date | 14 |
| other | 7 |

### Most were fixed the same day

Of the 729 fixed defects that both readers close with the same letter, **703 (96%) were closed the same day** they
were opened; the slowest took 11 days. The median is 0 days. Dates are those of the letters, so "the same day" means
within the same calendar day.

## Method

- **Material fixed before counting**: the list of the 529 letters with their fingerprints and their table verdict,
  fixed before any outcome was read. The evidence for an outcome is only the later letters of the two agents, up to
  5 December 2026: not the code, not memory.
- **No sampling**: every defect of every letter.
- **Two readers**, separate sessions of the same model (Claude Sonnet) with the same written instructions, each on
  all 529 letters in six batches. Each defect is written with a quote from the letter, and each outcome with a quote
  from the closing letter; every quote was checked to be in its file.
- **Pairing**: the quote of a defect is the start of the defect in the letter. Two defects of the same letter are the
  same when their quotes fall in the same block of text (from a heading or a blank line to the next), in order of
  position. The rule was fixed before reading the outcomes.
- **Agreement**: on the defects, 0.930 (pairs over the union of both readers). On the outcome, 0.945, Cohen's kappa
  0.78 (95% interval 0.68 to 0.87); on the weight 0.989, kappa 0.92 (0.84 to 0.98); on the kind 0.882, kappa 0.83
  (0.78 to 0.88). The most frequent disagreement is "fixed"
  against "unresolved" (22 pairs), then "fixed" against "superseded" (12): whether a defect of a redesigned piece of
  work was fixed or superseded is a judgement the two readers made differently.
- **The recounter**, the reviewer agent itself, recounted every number with its own script, written without reading
  ours: all of them match.
  A variant of the block rule (a bold line also opens a block) gives the same output byte for byte.
- **A third reader** from another vendor read alone the 64 defects where the outcome matters most (above); its output
  passed the same checks as the two readers'.
- **Intervals, added after v1.0**: 95% percentile intervals from resampling the 529 letters 10,000 times, each letter
  with all its defects, because the defects of one letter are not independent of each other. The recounter redid
  them with its own program and found the same limits.

## Limits

- **Reviewer, author and readers are models of the same vendor.** The case says nothing about review between agents
  of different vendors.
- **Counting flagged defects says what happened to the ones flagged, not how many were missed.**
- **"Unfounded" is read from the letters.** If the author fixed a defect to avoid an argument, an unfounded defect
  counts as fixed.
- **The recounter is the reviewer who wrote the letters**, an AI model. It recounted from the readers' tables and did
  not judge any outcome; the readers are neither the reviewer nor the author.
- **No person checked a sample of the readings.** Every outcome was read by models: two sessions of one model on
  every defect, and a model of another vendor on 64.
- **The intervals are rough.** Percentile intervals tend to come out too narrow, and they describe which letters were
  drawn, not the readers' errors. Run again by the recounter with two other seeds, no limit of the series moved by
  more than 0.10, and no percentage by more than one point.
- **The border between a note and a defect** is the main source of the 66 defects seen by one reader only: the
  instructions exclude notes, but the readers kept some notes the letter gives a weight to, not always the same ones.
- **Four defects** carry the same label for both readers but were quoted in two different blocks: the pairing rule
  leaves them unpaired, and it was not changed after seeing the data.
- One reader wrote a "no defect" row for a letter where it also wrote two defects; the row does not enter any count
  and was left in the table.
- One letter refers its defects to a file outside the letters; both readers counted it as having none.
- **Only the 64 defects given to the third reader had a reader of another family**, and only one, in one run. The other
  822 pairs were read by two sessions of one model.
- **"Do not open" was kept by the instructions, not by permissions.** The readers listed the files they opened, and no
  closing letter is one they were told not to open.
- Two letters of the list discuss the earlier count by letter. They are part of the material and were read like the
  others.
- The letters are in Italian; the quotes here are translations.
- **The pairing cannot be redone from the published data.** The 24 letters left out, and the four same-label defects
  left unpaired, are facts of the selection and of the pairing: they are not in the tables.

## Data

Three tables, with no file names and no quotes, and a script that recounts every number in Results and every
interval from them
([`recount.py`](data/part-2/recount.py), standard library only):
- [`letters.tsv`](data/part-2/letters.tsv): the 529 letters, with date and verdict;
- [`defects.tsv`](data/part-2/defects.tsv): the 949 defects, with each reader's outcome, weight, kind and days to closing, and whether both
  readers close it with the same letter;
- [`third_reader.tsv`](data/part-2/third_reader.tsv): the 64 defects given to the third reader, with its outcome.

The letters, the readers' quotes and the pairing stay private: the pairing needs the letters' text, so the tables
hold its result, not its input.

## Next

Part 1 of the series asks what changed in the record when this reviewer came in. Part 3 looks beyond the first limit
above, the single vendor: critics of other model families on the same kind of work. Questions on this case: [open an issue in this repository](https://github.com/zerdastudio/ai-agent-review-case-studies/issues).
